import asyncio
from collections.abc import Awaitable, Callable

import httpx
import pytest

from app.celery import tasks
from app.repositories.comment_repository import CommentRepository
from app.repositories.post_repository import PostRepository
from app.schemas.comment import CommentInDB
from app.schemas.post import PostInDB
from app.db.unit_of_work import UnitOfWork
from tests.fixtures import async_session_maker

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


def is_blocked(record: Record) -> bool:
    async def load() -> bool:
        async with async_session_maker() as session:
            return (await TASKS[type(record)][1](session).get_by_id(record.id)).is_blocked

    return asyncio.get_event_loop().run_until_complete(load())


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
