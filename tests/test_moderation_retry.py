import asyncio
from collections.abc import Awaitable, Callable
from datetime import datetime, timedelta

import httpx
import pytest

from app.celery import tasks
from app.celery.app import celery
from app.core.utils import utc_now
from app.repositories.comment_repository import CommentRepository
from app.repositories.post_repository import PostRepository
from app.schemas.comment import CommentInDB
from app.schemas.post import PostInDB
from app.db.unit_of_work import UnitOfWork
from app.repositories.outbox_repository import OutboxRepository
from app.schemas.comment import CommentUpdate
from app.schemas.post import PostUpdate
from app.schemas.user import UserInDB
from app.services.comment_service import CommentService
from app.services.post_service import PostService
from tests.fixtures import async_session_maker, create_post

CLEAN = httpx.Response(200, json={"choices": [{"message": {"content": "no"}}]})
OFFENSIVE = httpx.Response(200, json={"choices": [{"message": {"content": "yes"}}]})
NO_ANSWER = httpx.Response(200, json={"choices": [{"message": {"content": None}}]})
TIMEOUT = httpx.ReadTimeout("too slow")

TASKS = {
    PostInDB: (tasks.validate_post_content, PostRepository),
    CommentInDB: (tasks.validate_comment_content, CommentRepository),
}

type Record = PostInDB | CommentInDB


class FakeProvider:
    """Gives the queued replies in order and repeats the last one."""

    def __init__(self) -> None:
        self.replies: list[httpx.Response | Exception] = []
        self.requests = 0
        self.before_reply: Callable[[], Awaitable[None]] | None = None

    async def handle(self, request: httpx.Request) -> httpx.Response:
        self.requests += 1
        if self.before_reply:
            await self.before_reply()
        reply = self.replies.pop(0) if len(self.replies) > 1 else self.replies[0]
        if isinstance(reply, Exception):
            raise reply
        return httpx.Response(reply.status_code, content=reply.content)


@pytest.fixture
def provider(monkeypatch) -> FakeProvider:
    provider = FakeProvider()
    real_client = httpx.AsyncClient
    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda **kwargs: real_client(transport=httpx.MockTransport(provider.handle), **kwargs),
    )
    monkeypatch.setattr(tasks, "async_session", async_session_maker)
    return provider


@pytest.fixture(params=["test_post", "test_comment"])
def record(request) -> Record:
    return request.getfixturevalue(request.param)


async def change(record: Record, **fields) -> None:
    async with UnitOfWork(async_session_maker) as uow:
        await TASKS[type(record)][1](uow.session).update_by_id(record.id, **fields)


async def delete(record: Record) -> None:
    async with UnitOfWork(async_session_maker) as uow:
        await TASKS[type(record)][1](uow.session).delete_by_id(record.id)


def run_check(record: Record):
    """Run the task in this process; Celery then runs its retries at once, without waiting."""
    return TASKS[type(record)][0].apply(args=[record.id])


def run(coroutine):
    return asyncio.get_event_loop().run_until_complete(coroutine)


def load(record: Record):
    async def get():
        async with async_session_maker() as session:
            return await session.get(TASKS[type(record)][1].model, record.id)

    return run(get())


def is_blocked(record: Record) -> bool:
    return load(record).is_blocked


def unchecked_at(record: Record) -> datetime | None:
    return load(record).unchecked_at


@pytest.mark.parametrize(
    "failure", [TIMEOUT, httpx.Response(429), httpx.Response(503), NO_ANSWER], ids=repr
)
def test_check_is_retried_after_a_temporary_failure(provider, record, failure):
    provider.replies = [failure, OFFENSIVE]

    run_check(record)

    assert provider.requests == 2
    assert is_blocked(record) is True


def test_clean_text_stays_visible_after_a_retry(provider, record):
    provider.replies = [TIMEOUT, CLEAN]

    run_check(record)

    assert provider.requests == 2
    assert is_blocked(record) is False


def test_unchecked_text_is_hidden_after_the_last_retry(provider, record):
    provider.replies = [TIMEOUT]

    run_check(record)

    assert is_blocked(record) is True
    assert provider.requests == 1 + tasks.MODERATION_MAX_RETRIES


@pytest.mark.parametrize("status_code", [400, 401, 413])
def test_permanent_failure_hides_the_text_without_a_retry(provider, record, status_code):
    provider.replies = [httpx.Response(status_code)]

    run_check(record)

    assert is_blocked(record) is True
    assert provider.requests == 1


def test_failed_check_of_old_text_does_not_hide_the_new_text(provider, record):
    provider.replies = [httpx.Response(400)]
    provider.before_reply = lambda: change(record, content="new content")

    run_check(record)

    assert is_blocked(record) is False


def test_retry_stops_when_the_record_was_deleted(provider, record):
    provider.replies = [TIMEOUT]
    provider.before_reply = lambda: delete(record)

    result = run_check(record)

    assert provider.requests == 1
    assert isinstance(result.result, ValueError)


LONG_AGO = timedelta(hours=2)


def recheck() -> None:
    result = tasks.recheck_unchecked_content.apply()
    assert result.successful(), result.result


@pytest.fixture
def hidden_record(record: Record) -> Record:
    """A record hidden two hours ago because its check failed."""
    run(change(record, is_blocked=True, unchecked_at=utc_now() - LONG_AGO))
    return record


@pytest.mark.parametrize("reply, blocked", [(CLEAN, False), (OFFENSIVE, True)])
def test_answer_clears_the_unchecked_mark(provider, record, reply, blocked):
    assert unchecked_at(record) is not None
    provider.replies = [reply]

    run_check(record)

    assert is_blocked(record) is blocked
    assert unchecked_at(record) is None


@pytest.mark.parametrize("reply", [TIMEOUT, httpx.Response(401)], ids=repr)
def test_failed_check_keeps_the_unchecked_mark(provider, record, reply):
    provider.replies = [reply]

    run_check(record)

    assert unchecked_at(record) is not None


@pytest.mark.parametrize("reply, blocked", [(CLEAN, False), (OFFENSIVE, True)])
def test_recheck_settles_hidden_content_after_an_outage(provider, hidden_record, reply, blocked):
    provider.replies = [reply]

    recheck()
    recheck()

    assert is_blocked(hidden_record) is blocked
    assert unchecked_at(hidden_record) is None
    assert provider.requests == 1


def test_recheck_covers_visible_content_whose_retry_was_lost(provider, record):
    run(change(record, unchecked_at=utc_now() - LONG_AGO))
    provider.replies = [OFFENSIVE]

    recheck()

    assert is_blocked(record) is True


def test_recheck_leaves_new_and_checked_content_alone(provider, record):
    provider.replies = [OFFENSIVE]

    recheck()
    run(change(record, unchecked_at=None))
    recheck()

    assert provider.requests == 0


def test_recheck_ignores_the_result_for_text_edited_meanwhile(provider, hidden_record):
    provider.replies = [CLEAN]
    provider.before_reply = lambda: change(
        hidden_record, content="new content", unchecked_at=utc_now()
    )

    recheck()

    assert is_blocked(hidden_record) is True
    assert unchecked_at(hidden_record) is not None


def old_posts(user: UserInDB, count: int) -> list[PostInDB]:
    """Unchecked posts, the oldest first."""
    posts = [run(create_post(user.id)) for _ in range(count)]
    for n, post in enumerate(posts):
        run(change(post, unchecked_at=utc_now() - LONG_AGO + timedelta(minutes=n)))
    return posts


def test_recheck_stops_while_the_provider_is_unavailable(provider, test_user):
    first, second = old_posts(test_user, 2)
    provider.replies = [TIMEOUT]

    recheck()
    assert provider.requests == 1
    assert is_blocked(first) is True

    provider.replies = [CLEAN]
    recheck()
    assert unchecked_at(second) is None
    assert unchecked_at(first) is not None
    assert provider.requests == 2


def test_refused_text_does_not_hold_back_the_others(provider, test_user):
    refused, other = old_posts(test_user, 2)
    provider.replies = [httpx.Response(400), CLEAN]

    recheck()

    assert is_blocked(refused) is True
    assert unchecked_at(other) is None


def test_recheck_takes_a_limited_batch(provider, test_user, monkeypatch):
    monkeypatch.setattr(tasks, "RECHECK_BATCH_SIZE", 2)
    old_posts(test_user, 3)
    provider.replies = [CLEAN]

    recheck()

    assert provider.requests == 2


def test_recheck_continues_after_a_deleted_record(provider, test_user):
    first, second, third = old_posts(test_user, 3)
    provider.replies = [CLEAN]
    provider.before_reply = lambda: delete(second)

    recheck()

    assert unchecked_at(third) is None


def test_recheck_is_scheduled():
    scheduled = {entry["task"] for entry in celery.conf.beat_schedule.values()}

    assert tasks.recheck_unchecked_content.name in scheduled


def test_edit_marks_the_text_as_unchecked(test_user, test_post, test_comment):
    for record in (test_post, test_comment):
        run(change(record, unchecked_at=None))

    async def edit() -> None:
        async with UnitOfWork(async_session_maker) as uow:
            outbox = OutboxRepository(uow.session)
            posts = PostService(PostRepository(uow.session), outbox, uow)
            comments = CommentService(CommentRepository(uow.session), outbox, uow)
            await posts.update_by_id(test_post.id, PostUpdate(title="new"), test_user)
            await comments.update_by_id(test_comment.id, test_user, CommentUpdate(content="new"))

    run(edit())

    assert unchecked_at(test_post) is not None
    assert unchecked_at(test_comment) is not None


def test_auto_reply_is_not_marked_as_unchecked(test_post, monkeypatch):
    class FakeReplyGenerator:
        async def generate_post_reply(self, title: str, content: str) -> str:
            return "auto reply"

    monkeypatch.setattr(tasks, "async_session", async_session_maker)
    monkeypatch.setattr(tasks, "get_reply_generator", FakeReplyGenerator)

    tasks.create_reply_for_post.apply(args=[test_post.id])

    async def replies() -> list[CommentInDB]:
        async with async_session_maker() as session:
            return await CommentRepository(session).get_list(post_id=test_post.id)

    [reply] = run(replies())
    assert unchecked_at(reply) is None
