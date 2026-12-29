import json
from typing import AsyncGenerator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth.utils import create_access_token
from app.main import app
from app.repositories.comment_repository import CommentRepository
from app.repositories.post_repository import PostRepository
from app.repositories.user_repository import UserRepository
from app.schemas.post import PostFilterParams, PostInDB
from app.schemas.user import UserInDB
from tests.fixtures import create_comment, create_post, create_user, engine_test

POSTS_URL = "/api/v1/posts/"
COMMENTS_URL = "/api/v1/comments/"


@pytest.fixture
async def reader(session: AsyncSession) -> UserInDB:
    user = await create_user("reader-")
    await UserRepository(session).update_by_id(user.id, is_active=True)
    await session.commit()
    return user


@pytest.fixture
async def client(reader: UserInDB) -> AsyncGenerator[AsyncClient, None]:
    token = create_access_token({"user_id": reader.id})
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
        headers={"Authorization": f"Bearer {token}"},
    ) as client:
        yield client


@pytest.fixture
def queries():
    """Records the SELECT statements sent to the database."""
    seen: list[str] = []

    def record(conn, cursor, statement, parameters, context, executemany):
        if statement.lstrip().upper().startswith("SELECT"):
            seen.append(statement)

    event.listen(engine_test.sync_engine, "before_cursor_execute", record)
    yield seen
    event.remove(engine_test.sync_engine, "before_cursor_execute", record)


async def add_comments(session: AsyncSession, post: PostInDB, visible: int, blocked: int) -> None:
    for _ in range(visible):
        await create_comment(post.owner_id, post.id)
    to_block = [await create_comment(post.owner_id, post.id) for _ in range(blocked)]
    for comment in to_block:
        await CommentRepository(session).update_by_id(comment.id, is_blocked=True)
    await session.commit()


async def test_posts_have_their_own_author_and_count(client, session, test_user):
    quiet = await create_post(test_user.id)
    other_user = await create_user()
    busy = await create_post(other_user.id)
    await add_comments(session, busy, visible=2, blocked=1)

    page = (await client.get(POSTS_URL)).json()

    assert [(p["id"], p["owner_username"], p["comments_count"]) for p in page["items"]] == [
        (busy.id, other_user.username, 2),
        (quiet.id, test_user.username, 0),
    ]


async def test_single_post_counts_only_visible_comments(client, session, test_post, test_user):
    await add_comments(session, test_post, visible=1, blocked=2)

    post = (await client.get(f"{POSTS_URL}{test_post.id}")).json()

    assert post["owner_username"] == test_user.username
    assert post["comments_count"] == 1


async def test_newest_posts_come_first_across_pages(client, test_user):
    ids = [(await create_post(test_user.id)).id for _ in range(3)]

    first = (await client.get(POSTS_URL, params={"limit": 2, "page": 1})).json()
    second = (await client.get(POSTS_URL, params={"limit": 2, "page": 2})).json()

    assert [post["id"] for post in first["items"]] == [ids[2], ids[1]]
    assert [post["id"] for post in second["items"]] == [ids[0]]


async def test_created_and_updated_post_have_author_and_count(client, session, reader):
    created = await client.post(POSTS_URL, json={"title": "Title", "content": "Text"})
    assert created.status_code == 200
    assert created.json()["owner_username"] == reader.username
    assert created.json()["comments_count"] == 0

    post = await PostRepository(session).get_by_id(created.json()["id"])
    await add_comments(session, post, visible=1, blocked=0)
    updated = await client.patch(f"{POSTS_URL}{post.id}", json={"title": "New title"})

    assert updated.json()["title"] == "New title"
    assert updated.json()["owner_username"] == reader.username
    assert updated.json()["comments_count"] == 1


async def test_search_results_have_author_and_count(
    client, session, test_post, test_user, monkeypatch
):
    class FakeElasticsearchClient:
        async def search_by_template(self, **kwargs) -> dict:
            return {"hits": {"hits": [{"_id": str(test_post.id)}]}}

    monkeypatch.setattr(
        "app.repositories.post_repository.AsyncElasticsearchClient", FakeElasticsearchClient
    )
    await add_comments(session, test_post, visible=1, blocked=0)

    [post] = (await client.get(f"{POSTS_URL}search", params={"query": "any"})).json()

    assert (post["owner_username"], post["comments_count"]) == (test_user.username, 1)


async def test_comments_have_their_author_in_every_answer(client, reader, test_post, test_user):
    await create_comment(test_user.id, test_post.id)

    created = await client.post(COMMENTS_URL, json={"content": "Hi", "post_id": test_post.id})
    url = f"{COMMENTS_URL}{created.json()['id']}"
    answers = [created, await client.get(url), await client.patch(url, json={"content": "Hello"})]
    listed = (await client.get(f"{POSTS_URL}{test_post.id}/comments/")).json()

    assert [answer.json()["owner_username"] for answer in answers] == [reader.username] * 3
    assert [comment["owner_username"] for comment in listed["items"]] == [
        test_user.username,
        reader.username,
    ]


async def test_answers_have_no_other_user_fields(client, test_comment):
    post = (await client.get(POSTS_URL)).json()["items"][0]
    comment = (await client.get(COMMENTS_URL)).json()["items"][0]

    assert set(post) == {
        "id",
        "title",
        "content",
        "owner_id",
        "owner_username",
        "comments_count",
        "date_posted",
    }
    assert set(comment) == {
        "id",
        "content",
        "post_id",
        "owner_id",
        "owner_username",
        "date_posted",
        "is_blocked",
        "is_auto_reply",
    }


@pytest.mark.parametrize("url", [POSTS_URL, COMMENTS_URL])
async def test_query_count_does_not_grow_with_the_page(client, queries, url):
    for _ in range(4):
        author = await create_user()
        post = await create_post(author.id)
        await create_comment(author.id, post.id)

    counts = []
    for limit in (1, 4):
        queries.clear()
        response = await client.get(url, params={"limit": limit})
        assert len(response.json()["items"]) == limit
        counts.append(len(queries))

    assert counts[0] == counts[1]


async def test_page_cached_before_the_new_fields_is_ignored(client, fake_redis, test_post):
    old_post = {"id": test_post.id, "title": "t", "content": "c", "owner_id": 1}
    old_page = {"items": [old_post], "total_pages": 1, "current_page": 1, "limit": 5}
    old_key = f"posts:v0:{PostFilterParams().model_dump_json()}"
    await fake_redis.set(old_key, json.dumps(old_page))

    response = await client.get(POSTS_URL)

    assert response.status_code == 200
    assert "comments_count" in response.json()["items"][0]
