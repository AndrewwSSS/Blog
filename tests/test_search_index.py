from app.celery import tasks
from app.schemas.post import PostInDB
from tests.fixtures import async_session_maker


async def test_updating_a_post_sends_only_the_searched_fields(test_post: PostInDB, monkeypatch):
    sent = []

    class FakeElasticsearchClient:
        async def update_document(self, **kwargs) -> None:
            sent.append(kwargs)

    monkeypatch.setattr(tasks, "async_session", async_session_maker)
    monkeypatch.setattr(tasks, "AsyncElasticsearchClient", FakeElasticsearchClient)

    await tasks.run_update_post_document(test_post.id)

    assert sent == [
        {
            "index_name": "posts",
            "document_id": test_post.id,
            "updated_document": {"doc": {"title": test_post.title, "content": test_post.content}},
        }
    ]
