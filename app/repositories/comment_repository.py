from datetime import date, datetime

from sqlalchemy import Date, Integer, Select, func, select

from app.models import CommentDB, PostDB
from app.repositories.moderated_repository import ModeratedRepository
from app.schemas.comment import CommentInDB


class CommentRepository(ModeratedRepository):
    model = CommentDB
    pydantic_model = CommentInDB

    @staticmethod
    def _apply_filters(
        query: Select,
        owner_id: int = None,
        post_id: int = None,
        date_from: datetime = None,
        date_to: datetime = None,
        include_blocked: bool = False,
    ) -> Select:
        query = query.where(CommentDB.post.has(PostDB.is_blocked.is_(False)))
        if not include_blocked:
            query = query.where(CommentDB.is_blocked.is_(False))
        if owner_id is not None:
            query = query.where(CommentDB.owner_id == owner_id)
        if post_id is not None:
            query = query.where(CommentDB.post_id == post_id)
        if date_from:
            query = query.where(CommentDB.date_posted >= date_from)
        if date_to:
            query = query.where(CommentDB.date_posted <= date_to)
        return query

    async def is_post_visible(self, post_id: int) -> bool:
        """Return True if the post exists and is not blocked."""
        query = select(PostDB.id).where(PostDB.id == post_id, PostDB.is_blocked.is_(False))
        return await self.session.scalar(query) is not None

    async def get_list(
        self,
        offset: int = None,
        limit: int = None,
        owner_id: int = None,
        post_id: int = None,
        date_from: datetime = None,
        date_to: datetime = None,
        include_blocked: bool = False,
    ) -> list[CommentInDB]:
        """Return comments of visible posts, oldest first."""
        query = self._apply_filters(
            select(CommentDB), owner_id, post_id, date_from, date_to, include_blocked
        ).order_by(CommentDB.id)

        if offset:
            query = query.offset(offset)
        if limit:
            query = query.limit(limit)

        result = await self.session.execute(query)
        comments = result.scalars().all()
        return [CommentInDB.model_validate(comment) for comment in comments]

    async def count_list(
        self,
        owner_id: int = None,
        post_id: int = None,
        date_from: datetime = None,
        date_to: datetime = None,
        include_blocked: bool = False,
    ) -> int:
        query = self._apply_filters(
            select(func.count()).select_from(CommentDB),
            owner_id,
            post_id,
            date_from,
            date_to,
            include_blocked,
        )
        result = await self.session.execute(query)
        return result.scalar_one()

    async def get_analytics(self, date_from: date, date_to: date):
        # type_=Date makes SQLite's text result a date, as PostgreSQL already returns.
        day = func.date(CommentDB.date_posted, type_=Date)
        query = (
            select(
                day.label("date"),
                func.count(CommentDB.id).label("total_comments"),
                func.sum(func.cast(CommentDB.is_blocked, Integer)).label("blocked_comments"),
            )
            .where(day >= date_from)
            .where(day <= date_to)
            .group_by(day)
            .order_by(day)
        )

        result = await self.session.execute(query)
        return result.all()
