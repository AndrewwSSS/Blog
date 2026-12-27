from collections.abc import AsyncGenerator
from datetime import datetime, timedelta

import pytest
from httpx import ASGITransport, AsyncClient

from app.celery import tasks
from app.core.auth.utils import create_access_token
from app.core.security import get_password_hash
from app.main import app
from app.repositories.comment_repository import CommentRepository
from app.repositories.post_repository import PostRepository
from app.repositories.user_repository import UserRepository
from app.schemas.comment import CommentInDB
from app.schemas.post import PostInDB
from app.schemas.user import (
    LOGIN_USERNAME_MAX_LENGTH,
    PASSWORD_MAX_LENGTH,
    PASSWORD_MIN_LENGTH,
    USERNAME_MAX_LENGTH,
    USERNAME_MIN_LENGTH,
    UserInDB,
)
from app.services import user_service
from tests.conftest import SentTask
from tests.fixtures import async_session_maker

REGISTER_URL = "/api/v1/users/register"
LOGIN_URL = "/api/v1/users/token"
ME_URL = "/api/v1/users/me"
POSTS_URL = "/api/v1/posts/"
COMMENTS_URL = "/api/v1/comments/"


@pytest.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    async with AsyncClient(
        transport=ASGITransport(app=app, raise_app_exceptions=False), base_url="http://test"
    ) as client:
        yield client


def registration(username: str = "alice", password: str = "a" * PASSWORD_MIN_LENGTH) -> dict:
    return {"username": username, "email": f"{username}@example.com", "password": password}


@pytest.mark.parametrize(
    "password, expected",
    [
        ("a" * (PASSWORD_MIN_LENGTH - 1), 422),
        ("a" * PASSWORD_MIN_LENGTH, 201),
        ("a" * PASSWORD_MAX_LENGTH, 201),
        ("a" * (PASSWORD_MAX_LENGTH + 1), 422),
    ],
)
async def test_register_password_length_limits(client: AsyncClient, password: str, expected: int):
    response = await client.post(REGISTER_URL, json=registration(password=password))

    assert response.status_code == expected


@pytest.mark.parametrize(
    "username, expected",
    [
        ("a" * (USERNAME_MIN_LENGTH - 1), 422),
        ("a" * USERNAME_MIN_LENGTH, 201),
        ("a" * USERNAME_MAX_LENGTH, 201),
        ("a" * (USERNAME_MAX_LENGTH + 1), 422),
    ],
)
async def test_register_username_length_limits(client: AsyncClient, username: str, expected: int):
    response = await client.post(REGISTER_URL, json=registration(username=username))

    assert response.status_code == expected


async def test_huge_password_is_rejected_before_hashing(client: AsyncClient, monkeypatch):
    hashed = []
    monkeypatch.setattr(user_service, "get_password_hash", lambda pw: hashed.append(pw) or "x")

    response = await client.post(REGISTER_URL, json=registration(password="a" * 1_000_000))

    assert response.status_code == 422
    assert hashed == []


@pytest.mark.parametrize(
    "payload",
    [
        {"username": "alice", "password": "a" * (PASSWORD_MAX_LENGTH + 1)},
        {"username": "a" * (LOGIN_USERNAME_MAX_LENGTH + 1), "password": "password123"},
    ],
)
async def test_login_rejects_too_long_input(client: AsyncClient, payload: dict):
    response = await client.post(LOGIN_URL, json=payload)

    assert response.status_code == 422


async def test_existing_account_with_short_password_can_still_log_in(
    client: AsyncClient, test_user: UserInDB, session
):
    await UserRepository(session).update_by_id(
        test_user.id, hashed_password=get_password_hash("pw"), is_active=True
    )
    await session.commit()

    response = await client.post(LOGIN_URL, json={"username": test_user.username, "password": "pw"})

    assert response.status_code == 200
    assert len(test_user.username) > USERNAME_MAX_LENGTH


@pytest.fixture
async def user_client(
    client: AsyncClient, test_user: UserInDB, session
) -> AsyncGenerator[AsyncClient, None]:
    """A client logged in as test_user."""
    await UserRepository(session).update_by_id(test_user.id, is_active=True, post_auto_reply=True)
    await session.commit()
    token = create_access_token(data={"user_id": test_user.id})
    client.headers["Authorization"] = f"Bearer {token}"
    yield client


@pytest.mark.parametrize(
    "value, expected",
    [
        ("0.5", 422),
        ("1", 200),
        ("86400", 200),
        ("86401", 422),
        ("1e12", 422),
        ("1e400", 422),
        ("Infinity", 422),
        ("-Infinity", 422),
        ("NaN", 422),
    ],
)
async def test_reply_after_limits(user_client: AsyncClient, value: str, expected: int):
    response = await user_client.put(
        ME_URL,
        content=f'{{"reply_after": {value}}}',
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == expected


@pytest.mark.parametrize("saved", [1e12, float("inf")])
async def test_user_with_a_huge_saved_delay_can_create_posts(
    user_client: AsyncClient, test_user: UserInDB, session, sent_tasks: list[SentTask], saved: float
):
    await UserRepository(session).update_by_id(test_user.id, reply_after=saved)
    await session.commit()

    response = await user_client.post(POSTS_URL, json={"title": "t", "content": "c"})
    profile = await user_client.get(ME_URL)

    assert response.status_code == 200
    [reply_at] = [t.eta for t in sent_tasks if t.short_name == "create_reply_for_post"]
    assert reply_at == datetime.fromisoformat(response.json()["date_posted"]) + timedelta(days=1)
    assert profile.json()["reply_after"] == 86400


POST_LIMITS = [
    ({"title": ""}, 422),
    ({"title": "a"}, 200),
    ({"title": "a" * 200}, 200),
    ({"title": "a" * 201}, 422),
    ({"content": ""}, 422),
    ({"content": "a" * 20_000}, 200),
    ({"content": "a" * 20_001}, 422),
]


@pytest.mark.parametrize("fields, expected", POST_LIMITS)
async def test_new_post_limits(user_client: AsyncClient, fields: dict, expected: int):
    response = await user_client.post(POSTS_URL, json={"title": "t", "content": "c"} | fields)

    assert response.status_code == expected


@pytest.mark.parametrize("fields, expected", POST_LIMITS)
async def test_edited_post_limits(
    user_client: AsyncClient, test_post: PostInDB, fields: dict, expected: int
):
    other_field = {"content": "c"} if "title" in fields else {"title": "t"}

    response = await user_client.patch(f"{POSTS_URL}{test_post.id}", json=other_field | fields)

    assert response.status_code == expected


@pytest.mark.parametrize("length, expected", [(0, 422), (1, 200), (2_000, 200), (2_001, 422)])
async def test_comment_limits(
    user_client: AsyncClient, test_comment: CommentInDB, length: int, expected: int
):
    content = "a" * length

    created = await user_client.post(
        COMMENTS_URL, json={"content": content, "post_id": test_comment.post_id}
    )
    edited = await user_client.patch(f"{COMMENTS_URL}{test_comment.id}", json={"content": content})

    assert (created.status_code, edited.status_code) == (expected, expected)


async def test_old_long_texts_can_still_be_read(
    user_client: AsyncClient, test_post: PostInDB, test_comment: CommentInDB, session
):
    long_text = "a" * 30_000
    await PostRepository(session).update_by_id(test_post.id, title=long_text, content=long_text)
    await CommentRepository(session).update_by_id(test_comment.id, content=long_text)
    await session.commit()

    post = await user_client.get(f"{POSTS_URL}{test_post.id}")
    posts = await user_client.get(POSTS_URL)
    comment = await user_client.get(f"{COMMENTS_URL}{test_comment.id}")

    assert post.json()["title"] == posts.json()["items"][0]["content"] == long_text
    assert comment.json()["content"] == long_text


async def test_long_auto_reply_is_shortened(test_post: PostInDB, session, monkeypatch):
    class LongReplyGenerator:
        async def generate_post_reply(self, title: str, content: str) -> str:
            return "a" * 2_001

    monkeypatch.setattr(tasks, "async_session", async_session_maker)
    monkeypatch.setattr(tasks, "get_reply_generator", LongReplyGenerator)

    await tasks._create_reply_for_post(test_post.id)

    [reply] = await CommentRepository(session).get_list(post_id=test_post.id)
    assert reply.content == "a" * 2_000
