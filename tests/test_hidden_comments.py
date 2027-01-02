from datetime import datetime
from typing import AsyncGenerator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth.utils import create_access_token
from app.main import app
from app.repositories.comment_repository import CommentRepository
from app.repositories.user_repository import UserRepository
from app.schemas.comment import CommentInDB
from app.schemas.post import PostInDB
from app.schemas.user import UserInDB
from tests.fixtures import create_comment, create_user

COMMENTS_URL = "/api/v1/comments/"


@pytest.fixture
async def commenter() -> UserInDB:
    return await create_user("commenter-")


@pytest.fixture
async def client(
    test_user: UserInDB, commenter: UserInDB, session: AsyncSession, request
) -> AsyncGenerator[AsyncClient, None]:
    """A client logged in as the post's author, or as the commenter when the test asks for it."""
    user = commenter if getattr(request, "param", None) == "commenter" else test_user
    await UserRepository(session).update_by_id(user.id, is_active=True)
    await session.commit()
    token = create_access_token({"user_id": user.id})
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
        headers={"Authorization": f"Bearer {token}"},
    ) as client:
        yield client


@pytest.fixture
async def comments(test_post: PostInDB, commenter: UserInDB) -> list[CommentInDB]:
    return [await create_comment(commenter.id, test_post.id, f"text-{n}") for n in range(3)]


def discussion_url(post: PostInDB) -> str:
    return f"/api/v1/posts/{post.id}/comments/"


async def change(session: AsyncSession, comment: CommentInDB, **fields) -> None:
    await CommentRepository(session).update_by_id(comment.id, **fields)
    await session.commit()


@pytest.mark.parametrize("client", ["reader", "commenter"], indirect=True)
async def test_blocked_comment_is_a_placeholder_for_everyone(client, session, test_post, comments):
    # An automatic reply always belongs to the post's author, so this mark would tell who wrote it.
    await change(session, comments[1], is_blocked=True, is_auto_reply=True)

    response = await client.get(discussion_url(test_post))
    items = response.json()["items"]

    assert [item["id"] for item in items] == [comment.id for comment in comments]
    placeholder = items[1]
    assert datetime.fromisoformat(placeholder.pop("date_posted")) == comments[1].date_posted
    assert placeholder == {
        "id": comments[1].id,
        "post_id": test_post.id,
        "content": None,
        "owner_id": None,
        "owner_username": None,
        "is_blocked": True,
        "is_auto_reply": False,
    }
    assert comments[1].content not in response.text


async def test_author_name_is_nowhere_when_all_comments_are_blocked(
    client, session, test_post, comments, commenter
):
    for comment in comments:
        await change(session, comment, is_blocked=True)

    response = await client.get(discussion_url(test_post))

    assert len(response.json()["items"]) == 3
    assert commenter.username not in response.text
    assert "text-" not in response.text


async def test_filter_by_author_does_not_show_who_wrote_a_placeholder(
    client, session, test_post, comments, commenter
):
    await change(session, comments[1], is_blocked=True)

    page = (
        await client.get(discussion_url(test_post), params={"owner_id": commenter.id, "limit": 1})
    ).json()

    assert page["total_pages"] == 2
    page = (await client.get(discussion_url(test_post), params={"owner_id": commenter.id})).json()
    assert [item["id"] for item in page["items"]] == [comments[0].id, comments[2].id]


async def test_unblocked_comment_returns_to_its_place(client, session, test_post, comments):
    await change(session, comments[1], is_blocked=True)
    await change(session, comments[1], is_blocked=False)

    items = (await client.get(discussion_url(test_post))).json()["items"]

    assert [item["content"] for item in items] == [comment.content for comment in comments]


async def test_placeholders_count_in_pages_but_not_in_the_post(
    client, session, test_post, comments
):
    await change(session, comments[0], is_blocked=True)

    page = (await client.get(discussion_url(test_post), params={"limit": 2, "page": 2})).json()
    post = (await client.get(f"/api/v1/posts/{test_post.id}")).json()

    assert page["total_pages"] == 2
    assert [item["id"] for item in page["items"]] == [comments[2].id]
    assert post["comments_count"] == 2


async def test_unchecked_comment_is_shown_with_its_text(client, test_post, comments):
    # New comments wait for the check with unchecked_at set and are visible until it fails.
    items = (await client.get(discussion_url(test_post))).json()["items"]

    assert [item["content"] for item in items] == [comment.content for comment in comments]


async def test_post_id_in_the_query_does_not_change_the_post(client, test_post, comments):
    page = (await client.get(discussion_url(test_post), params={"post_id": 999})).json()

    assert len(page["items"]) == 3


async def test_other_endpoints_leave_blocked_comments_out(client, session, comments):
    await change(session, comments[1], is_blocked=True)

    listed = (await client.get(COMMENTS_URL)).json()
    single = await client.get(f"{COMMENTS_URL}{comments[1].id}")

    assert [item["id"] for item in listed["items"]] == [comments[0].id, comments[2].id]
    assert single.status_code == 404
