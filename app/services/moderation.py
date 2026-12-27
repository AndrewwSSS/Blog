import logging
from collections.abc import Awaitable

from app.core.cache import invalidate_posts_cache
from app.core.validation import get_content_validator
from app.core.validation.base_content_validator import (
    ContentCheckError,
    TemporaryContentCheckError,
)
from app.db.unit_of_work import UnitOfWork
from app.repositories.comment_repository import CommentRepository
from app.repositories.post_repository import PostRepository

logger = logging.getLogger(__name__)


async def _should_block(check: Awaitable[bool], subject: str, last_attempt: bool) -> bool:
    """Return True for an offensive text and for one that could not be checked.

    Raises TemporaryContentCheckError when the check can be tried again.
    """
    try:
        return not await check
    except ContentCheckError as e:
        if isinstance(e, TemporaryContentCheckError) and not last_attempt:
            raise
        logger.exception(f"{subject} could not be checked, so it will be hidden")
        return True


async def moderate_post(
    repository: PostRepository, uow: UnitOfWork, post_id: int, last_attempt: bool = True
) -> None:
    """Block or unblock a post according to the content validator.

    The result is ignored if the post was edited during the check: the edit queues its own check.

    Raises ValueError when the post does not exist, and TemporaryContentCheckError when the check
    can be tried again. A post that could not be checked on the last attempt is blocked.
    """
    post = await repository.get_by_id(post_id)
    if not post:
        raise ValueError("Post not found")

    check = get_content_validator().validate_post(post.content, post.title)
    should_block = await _should_block(check, f"Post {post_id}", last_attempt)
    if await repository.set_blocked(post_id, should_block, title=post.title, content=post.content):
        uow.after_commit(invalidate_posts_cache)
        logger.info(f"Post {post.id} is_blocked set to {should_block}")


async def moderate_comment(
    repository: CommentRepository, comment_id: int, last_attempt: bool = True
) -> None:
    """Block or unblock a comment according to the content validator.

    The result is ignored if the comment was edited during the check: the edit queues its own check.

    Raises ValueError when the comment does not exist, and TemporaryContentCheckError when the check
    can be tried again. A comment that could not be checked on the last attempt is blocked.
    """
    comment = await repository.get_by_id(comment_id)
    if not comment:
        raise ValueError("Comment not found")

    check = get_content_validator().validate_comment(comment.content)
    should_block = await _should_block(check, f"Comment {comment_id}", last_attempt)
    if await repository.set_blocked(comment_id, should_block, content=comment.content):
        logger.info(f"Comment {comment.id} is_blocked set to {should_block}")
