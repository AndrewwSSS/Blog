import asyncio
import logging
from datetime import timedelta

from sqlalchemy import null

from app.celery.app import celery
from app.core.reply_generators import get_reply_generator
from app.core.utils import utc_now
from app.core.validation.base_content_validator import TemporaryContentCheckError
from app.db.session import async_session
from app.db.unit_of_work import UnitOfWork
from app.core.async_elasticsearch_client import AsyncElasticsearchClient
from app.pubsub.outbox import delete_old_published_events, relay_pending_events
from app.repositories.comment_repository import CommentRepository
from app.repositories.outbox_repository import OutboxRepository
from app.repositories.post_repository import PostRepository
from app.schemas.comment import COMMENT_MAX_LENGTH, CommentCreate
from app.services.moderation import CheckResult, moderate_comment, moderate_post


logger = logging.getLogger(__file__)

MODERATION_MAX_RETRIES = 8
# The waits double from 10 seconds up to 10 minutes: about 30 minutes in total at most.
MODERATION_RETRY = {
    "autoretry_for": (TemporaryContentCheckError,),
    "max_retries": MODERATION_MAX_RETRIES,
    "retry_backoff": 10,
    "retry_backoff_max": 600,
    "retry_jitter": True,
}

# Longer than all retries of a check take, so a text still unchecked by then has no check left.
RECHECK_AFTER = timedelta(hours=1)
RECHECK_BATCH_SIZE = 20


def run_coroutine(coroutine):
    loop = asyncio.get_event_loop()
    if loop.is_running():
        asyncio.ensure_future(coroutine)
    else:
        loop.run_until_complete(coroutine)


@celery.task
def create_reply_for_post(post_id: int):
    run_coroutine(_create_reply_for_post(post_id))


@celery.task(bind=True, **MODERATION_RETRY)
def validate_post_content(self, post_id: int):
    last_attempt = self.request.retries >= self.max_retries
    run_coroutine(run_post_validation(post_id, last_attempt))


@celery.task(bind=True, **MODERATION_RETRY)
def validate_comment_content(self, comment_id: int):
    last_attempt = self.request.retries >= self.max_retries
    run_coroutine(run_comment_validation(comment_id, last_attempt))


@celery.task
def update_post_document(post_id: int):
    run_coroutine(run_update_post_document(post_id))


@celery.task
def add_post_to_elastic_search(post_id: int):
    run_coroutine(run_adding_post_to_elastic_search(post_id))


@celery.task
def delete_post_document(post_id: int):
    run_coroutine(run_delete_post_document(post_id))


@celery.task(name="outbox.publish_pending")
def publish_pending_outbox_events():
    run_coroutine(run_publish_pending_outbox_events())


@celery.task(name="outbox.delete_old_published")
def delete_old_outbox_events():
    run_coroutine(run_delete_old_outbox_events())


@celery.task(name="moderation.recheck_unchecked")
def recheck_unchecked_content():
    run_coroutine(run_recheck_unchecked_content())


async def run_publish_pending_outbox_events() -> None:
    async with UnitOfWork(async_session) as uow:
        published = await relay_pending_events(OutboxRepository(uow.session))
    if published:
        logger.info(f"Published {published} outbox events")


async def run_delete_old_outbox_events() -> None:
    async with UnitOfWork(async_session) as uow:
        deleted = await delete_old_published_events(OutboxRepository(uow.session))
    logger.info(f"Deleted {deleted} old outbox events")


async def run_delete_post_document(post_id: int):
    es_repo = AsyncElasticsearchClient()
    await es_repo.delete_document(
        index_name="posts",
        document_id=post_id,
    )


async def run_update_post_document(post_id: int):
    async with UnitOfWork(async_session) as uow:
        post_repo = PostRepository(uow.session)
        post = await post_repo.get_by_id(post_id)
        if not post:
            logger.error(f"Post with id {post_id} not found")
            return
        es_repo = AsyncElasticsearchClient()
        response = await es_repo.update_document(
            index_name="posts",
            document_id=post_id,
            updated_document={
                "doc": post.model_dump(exclude_none=True, exclude={"auto_replied_at"})
            },
        )
        logger.info(f"Update response: {response}")


async def run_post_validation(post_id: int, last_attempt: bool = True) -> CheckResult:
    async with UnitOfWork(async_session) as uow:
        return await moderate_post(PostRepository(uow.session), uow, post_id, last_attempt)


async def run_comment_validation(comment_id: int, last_attempt: bool = True) -> CheckResult:
    async with UnitOfWork(async_session) as uow:
        return await moderate_comment(CommentRepository(uow.session), comment_id, last_attempt)


async def run_recheck_unchecked_content() -> None:
    """Check the texts that have waited longest, and stop while the provider is unavailable."""
    before = utc_now() - RECHECK_AFTER
    async with UnitOfWork(async_session) as uow:
        post_ids = await PostRepository(uow.session).get_unchecked_ids(before, RECHECK_BATCH_SIZE)
        comment_ids = await CommentRepository(uow.session).get_unchecked_ids(
            before, RECHECK_BATCH_SIZE
        )

    checks = [(run_post_validation, post_id) for post_id in post_ids]
    checks += [(run_comment_validation, comment_id) for comment_id in comment_ids]
    for check, record_id in checks:
        try:
            result = await check(record_id)
        except ValueError as e:
            logger.info(f"Recheck of record {record_id} skipped: {e}")
            continue
        if result is CheckResult.UNAVAILABLE:
            logger.warning("AI provider unavailable, the remaining rechecks wait for the next run")
            return


async def run_adding_post_to_elastic_search(post_id: int):
    async with UnitOfWork(async_session) as uow:
        post_repo = PostRepository(uow.session)
        post = await post_repo.get_by_id(post_id)
        if not post:
            logger.error("Post not found in database")
            return
        es_repo = AsyncElasticsearchClient()

        await es_repo.create_document(
            index_name="posts",
            document_id=post.id,
            document={
                "id": post.id,
                "title": post.title,
                "content": post.content,
                "date_posted": post.date_posted,
            },
        )


async def _create_reply_for_post(post_id: int) -> None:
    async with UnitOfWork(async_session) as uow:
        post_repo = PostRepository(uow.session)
        post = await post_repo.get_by_id(post_id)
        if not post:
            raise ValueError("Post not found")
        if post.is_blocked:
            logger.info(f"Post {post_id} is blocked, reply canceled")
            return
        if post.auto_replied_at:
            logger.info(f"Post {post_id} already has an auto-reply")
            return
        reply_generator = get_reply_generator()
        reply_content = await reply_generator.generate_post_reply(
            post.title,
            post.content,
        )
        # Two runs of this task can overlap; only the one that claims the post adds the reply.
        if not await post_repo.claim_auto_reply(post_id):
            logger.info(f"Post {post_id} was auto-replied by another run")
            return

        comment_repo = CommentRepository(uow.session)
        comment = CommentCreate(
            content=reply_content[:COMMENT_MAX_LENGTH],
            post_id=post_id,
        )
        await comment_repo.create(
            **comment.model_dump(),
            owner_id=post.owner_id,
            # Auto-replies are not moderated. null(), because None would give the column default.
            unchecked_at=null(),
        )
