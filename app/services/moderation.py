import logging
from collections.abc import Awaitable
from datetime import datetime
from enum import Enum, auto

from app.core.cache import invalidate_posts_cache
from app.core.utils import utc_now
from app.core.validation import get_content_validator
from app.core.validation.base_content_validator import (
    ContentCheckError,
    TemporaryContentCheckError,
)
from app.db.unit_of_work import UnitOfWork
from app.repositories.comment_repository import CommentRepository
from app.repositories.post_repository import PostRepository

logger = logging.getLogger(__name__)


class CheckResult(Enum):
    CLEAN = auto()
    OFFENSIVE = auto()
    # Not checked: the provider is unavailable for now, or it refused the request.
    UNAVAILABLE = auto()
    REFUSED = auto()

    @property
    def is_blocked(self) -> bool:
        return self is not CheckResult.CLEAN

    @property
    def unchecked_at(self) -> datetime | None:
        return None if self in (CheckResult.CLEAN, CheckResult.OFFENSIVE) else utc_now()


async def _get_result(check: Awaitable[bool], subject: str, last_attempt: bool) -> CheckResult:
    """Wait for the check. Raises TemporaryContentCheckError when it can be tried again."""
    try:
        return CheckResult.CLEAN if await check else CheckResult.OFFENSIVE
    except TemporaryContentCheckError:
        if not last_attempt:
            raise
        logger.exception(f"{subject} could not be checked, so it will be hidden")
        return CheckResult.UNAVAILABLE
    except ContentCheckError:
        logger.exception(f"{subject} could not be checked, so it will be hidden")
        return CheckResult.REFUSED


async def moderate_post(
    repository: PostRepository, uow: UnitOfWork, post_id: int, last_attempt: bool = True
) -> CheckResult:
    """Block or unblock a post according to the content validator.

    The result is not saved if the post was edited during the check: the edit queues its own check.

    Raises ValueError when the post does not exist, and TemporaryContentCheckError when the check
    can be tried again. A post that could not be checked on the last attempt is blocked and stays
    marked as unchecked.
    """
    post = await repository.get_by_id(post_id)
    if not post:
        raise ValueError("Post not found")

    check = get_content_validator().validate_post(post.content, post.title)
    result = await _get_result(check, f"Post {post_id}", last_attempt)
    if await repository.save_check_result(
        post_id,
        is_blocked=result.is_blocked,
        unchecked_at=result.unchecked_at,
        title=post.title,
        content=post.content,
    ):
        uow.after_commit(invalidate_posts_cache)
        logger.info(f"Post {post_id} moderation result: {result.name}")
    return result


async def moderate_comment(
    repository: CommentRepository, comment_id: int, last_attempt: bool = True
) -> CheckResult:
    """Block or unblock a comment according to the content validator.

    The result is not saved if the comment was edited during the check: the edit queues its own
    check.

    Raises ValueError when the comment does not exist, and TemporaryContentCheckError when the check
    can be tried again. A comment that could not be checked on the last attempt is blocked and stays
    marked as unchecked.
    """
    comment = await repository.get_by_id(comment_id)
    if not comment:
        raise ValueError("Comment not found")

    check = get_content_validator().validate_comment(comment.content)
    result = await _get_result(check, f"Comment {comment_id}", last_attempt)
    if await repository.save_check_result(
        comment_id,
        is_blocked=result.is_blocked,
        unchecked_at=result.unchecked_at,
        content=comment.content,
    ):
        logger.info(f"Comment {comment_id} moderation result: {result.name}")
    return result
