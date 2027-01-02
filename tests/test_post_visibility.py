from typing import AsyncGenerator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth.utils import create_access_token
from app.main import app
from app.repositories.comment_repository import CommentRepository
from app.repositories.post_repository import PostRepository
from app.repositories.user_repository import UserRepository
from app.schemas.comment import CommentInDB
from app.schemas.post import PostInDB
from app.schemas.user import UserInDB
from tests.fixtures import create_comment, create_post

COMMENTS_URL = "/api/v1/comments/"
MISSING_ID = 999_999


@pytest.fixture
async def client(test_user: UserInDB, session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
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
async def hidden_post(test_user: UserInDB) -> PostInDB:
    return await create_post(test_user.id)


@pytest.fixture
async def hidden_comment(
    test_user: UserInDB, hidden_post: PostInDB, session: AsyncSession
) -> CommentInDB:
    """A comment that is not blocked itself, under a blocked post."""
    comment = await create_comment(test_user.id, hidden_post.id)
    await set_blocked(session, hidden_post, True)
    return comment


async def set_blocked(session: AsyncSession, post: PostInDB, is_blocked: bool) -> None:
    await PostRepository(session).update_by_id(post.id, is_blocked=is_blocked)
    await session.commit()


def discussion_url(post_id: int) -> str:
    return f"/api/v1/posts/{post_id}/comments/"


async def test_comments_of_a_hidden_post_return_the_same_404_as_the_post(
    client, hidden_post, hidden_comment
):
    post = await client.get(f"/api/v1/posts/{hidden_post.id}")
    comments = await client.get(discussion_url(hidden_post.id))

    assert comments.status_code == post.status_code == 404
    assert comments.json() == post.json()


@pytest.mark.parametrize("post_id", [0, MISSING_ID])
async def test_comments_of_a_missing_post_return_404(client, test_comment, post_id):
    response = await client.get(discussion_url(post_id))

    assert response.status_code == 404


async def test_visible_post_without_comments_returns_an_empty_page(client, test_post):
    response = await client.get(discussion_url(test_post.id))

    assert response.status_code == 200
    assert response.json()["items"] == []


async def test_comments_list_leaves_out_comments_of_hidden_posts(
    client, hidden_post, hidden_comment, test_comment
):
    everything = (await client.get(COMMENTS_URL, params={"limit": 1})).json()
    of_post = (await client.get(COMMENTS_URL, params={"post_id": hidden_post.id})).json()

    assert [item["id"] for item in everything["items"]] == [test_comment.id]
    assert everything["total_pages"] == 1
    assert of_post["items"] == []


async def test_single_comment_of_a_hidden_post_returns_404(client, hidden_comment):
    response = await client.get(f"{COMMENTS_URL}{hidden_comment.id}")

    assert response.status_code == 404


async def test_comment_on_a_hidden_post_is_rejected_like_on_a_missing_one(
    client, session, hidden_post, hidden_comment
):
    def body(post_id: int) -> dict:
        return {"content": "Hi", "post_id": post_id}

    hidden = await client.post(COMMENTS_URL, json=body(hidden_post.id))
    missing = await client.post(COMMENTS_URL, json=body(MISSING_ID))

    assert hidden.status_code == missing.status_code == 400
    assert hidden.json()["detail"] == f"Post with id {hidden_post.id} not found"
    assert missing.json()["detail"] == f"Post with id {MISSING_ID} not found"
    await set_blocked(session, hidden_post, False)
    listed = (await client.get(discussion_url(hidden_post.id))).json()
    assert [item["id"] for item in listed["items"]] == [hidden_comment.id]


async def test_author_can_still_edit_and_delete_a_comment_of_a_hidden_post(client, hidden_comment):
    url = f"{COMMENTS_URL}{hidden_comment.id}"

    edited = await client.patch(url, json={"content": "edited"})
    deleted = await client.delete(url)

    assert (edited.status_code, edited.json()["content"]) == (200, "edited")
    assert deleted.status_code == 204


async def test_comments_return_when_the_post_is_visible_again(
    client, session, hidden_post, hidden_comment
):
    await set_blocked(session, hidden_post, False)

    listed = (await client.get(discussion_url(hidden_post.id))).json()
    single = await client.get(f"{COMMENTS_URL}{hidden_comment.id}")

    assert [item["id"] for item in listed["items"]] == [hidden_comment.id]
    assert single.status_code == 200


@pytest.mark.parametrize("filter_name", ["post_id", "owner_id"])
async def test_filter_by_id_zero_matches_nothing(session, test_comment, filter_name):
    repository = CommentRepository(session)

    assert await repository.get_list(**{filter_name: 0}) == []
    assert await repository.count_list(**{filter_name: 0}) == 0


async def test_posts_filter_by_owner_id_zero_matches_nothing(session, test_post):
    assert await PostRepository(session).get_list(owner_id=0) == []
