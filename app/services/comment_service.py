from datetime import date

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from starlette import status

from app.core.utils import PagePaginator, utc_now
from app.db.unit_of_work import UnitOfWork
from app.pubsub.outbox import publish_now
from app.repositories.outbox_repository import OutboxRepository
from app.repositories.comment_repository import CommentRepository
from app.schemas.comment import (
    CommentCreate,
    CommentInDB,
    CommentUpdate,
    CommentFilterParams,
    PaginatedComments,
    PaginatedPostComments,
    PostCommentRead,
)
from app.schemas.user import UserInDB
from app.celery.tasks import validate_comment_content


class CommentService:
    def __init__(
        self,
        comment_repository: CommentRepository,
        outbox_repository: OutboxRepository,
        uow: UnitOfWork,
    ) -> None:
        self.repository = comment_repository
        self.outbox = outbox_repository
        self.uow = uow

    def _queue_moderation(self, comment_id: int) -> None:
        event = self.outbox.add_task(validate_comment_content.name, comment_id)
        self.uow.after_commit(publish_now, self.uow, self.outbox, [event])

    async def get_list(
        self,
        filter_params: CommentFilterParams,
    ) -> PaginatedComments:
        filters = filter_params.model_dump(exclude_none=True, exclude={"page", "limit"})
        paginator = PagePaginator(
            page=filter_params.page,
            limit=filter_params.limit,
            total_records=await self.repository.count_list(**filters),
        )
        comments = await self.repository.get_list(
            offset=paginator.offset,
            limit=paginator.limit,
            **filters,
        )

        return PaginatedComments(
            items=comments,
            total_pages=paginator.total_pages,
            current_page=paginator.page,
            limit=paginator.limit,
        )

    async def get_post_comments(
        self, post_id: int, filter_params: CommentFilterParams
    ) -> PaginatedPostComments:
        """Return the discussion of a post, with placeholders for blocked comments."""
        if not await self.repository.is_post_visible(post_id):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail=f"Post with id {post_id} not found"
            )

        filters = filter_params.model_dump(exclude_none=True, exclude={"page", "limit", "post_id"})
        # Filtering placeholders by author would show who wrote them.
        filters |= {"post_id": post_id, "include_blocked": filter_params.owner_id is None}
        paginator = PagePaginator(
            page=filter_params.page,
            limit=filter_params.limit,
            total_records=await self.repository.count_list(**filters),
        )
        comments = await self.repository.get_list(
            offset=paginator.offset,
            limit=paginator.limit,
            **filters,
        )

        return PaginatedPostComments(
            items=[PostCommentRead.from_comment(comment) for comment in comments],
            total_pages=paginator.total_pages,
            current_page=paginator.page,
            limit=paginator.limit,
        )

    async def create(self, comment: CommentCreate, user: UserInDB) -> CommentInDB:
        post_not_found = HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Post with id {comment.post_id} not found",
        )
        if not await self.repository.is_post_visible(comment.post_id):
            raise post_not_found
        try:
            comment_created = await self.repository.create(
                **comment.model_dump(exclude_none=True),
                owner_id=user.id,
            )
        except IntegrityError as e:
            # The post was deleted after the check.
            raise post_not_found from e

        self._queue_moderation(comment_created.id)
        return comment_created

    async def get_analytics(self, date_from: date, date_to: date) -> dict:
        return await self.repository.get_analytics(date_from, date_to)

    async def get_by_id(self, record_id: int, include_blocked: bool = False) -> CommentInDB:
        """Return a comment; without include_blocked, only one that readers can see."""
        comment = await self.repository.get_by_id(record_id)
        is_found = comment is not None and (
            include_blocked
            or (not comment.is_blocked and await self.repository.is_post_visible(comment.post_id))
        )
        if not is_found:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Comment with id {record_id} not found",
            )
        return comment

    async def update_by_id(
        self, record_id: int, current_user: UserInDB, comment_update: CommentUpdate
    ) -> CommentInDB:
        comment_to_update = await self.get_by_id(record_id, include_blocked=True)

        if comment_to_update.owner_id != current_user.id and not current_user.is_admin:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Permission denied")

        updated = await self.repository.update_by_id(
            record_id=record_id,
            **comment_update.model_dump(exclude_unset=True),
            unchecked_at=utc_now(),
            # An edited text is no longer the AI's.
            is_auto_reply=False,
        )

        if not updated:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
            )

        self._queue_moderation(record_id)
        return await self.get_by_id(record_id, include_blocked=True)

    async def delete_by_id(
        self,
        record_id: int,
        current_user: UserInDB,
    ) -> None:
        comment_to_delete = await self.get_by_id(record_id, include_blocked=True)

        if comment_to_delete.owner_id != current_user.id and not current_user.is_admin:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Permission denied")

        deleted = await self.repository.delete_by_id(
            record_id,
        )

        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
            )
