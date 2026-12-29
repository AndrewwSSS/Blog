from typing import AsyncGenerator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.celery import tasks
from app.core.auth.utils import create_access_token
from app.main import app
from app.repositories.user_repository import UserRepository
from app.schemas.post import PostInDB
from app.schemas.user import UserInDB
from tests.fixtures import async_session_maker

COMMENTS_URL = "/api/v1/comments/"


class FakeReplyGenerator:
    async def generate_post_reply(self, title: str, content: str) -> str:
        return "auto reply"


@pytest.fixture
async def client(test_user: UserInDB, session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """A client logged in as the author of test_post."""
    await UserRepository(session).update_by_id(test_user.id, is_active=True)
    await session.commit()
    token = create_access_token({"user_id": test_user.id})
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
        headers={"Authorization": f"Bearer {token}"},
    ) as client:
        yield client


@pytest.fixture
async def auto_reply(client: AsyncClient, test_post: PostInDB, monkeypatch) -> dict:
    """The automatic reply to test_post, as the API returns it."""
    monkeypatch.setattr(tasks, "async_session", async_session_maker)
    monkeypatch.setattr(tasks, "get_reply_generator", FakeReplyGenerator)
    await tasks._create_reply_for_post(test_post.id)
    [comment] = (await client.get(f"/api/v1/posts/{test_post.id}/comments/")).json()["items"]
    return comment


async def test_automatic_reply_is_marked(client: AsyncClient, auto_reply: dict):
    single = (await client.get(f"{COMMENTS_URL}{auto_reply['id']}")).json()

    assert auto_reply["is_auto_reply"] is True
    assert single["is_auto_reply"] is True


async def test_client_cannot_mark_a_comment(client: AsyncClient, test_post: PostInDB):
    body = {"content": "Hi", "post_id": test_post.id, "is_auto_reply": True}
    created = await client.post(COMMENTS_URL, json=body)
    url = f"{COMMENTS_URL}{created.json()['id']}"
    updated = await client.patch(url, json={"content": "Hello", "is_auto_reply": True})

    assert created.json()["is_auto_reply"] is False
    assert updated.json()["is_auto_reply"] is False
    assert (await client.get(url)).json()["is_auto_reply"] is False


async def test_edited_automatic_reply_becomes_a_normal_comment(
    client: AsyncClient, auto_reply: dict
):
    url = f"{COMMENTS_URL}{auto_reply['id']}"

    updated = await client.patch(url, json={"content": "My own words", "is_auto_reply": True})

    assert updated.json()["content"] == "My own words"
    assert updated.json()["is_auto_reply"] is False
