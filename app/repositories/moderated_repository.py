from datetime import datetime

from sqlalchemy import select, update

from app.repositories.AsyncDatabaseRepository import AsyncDatabaseRepository


class ModeratedRepository(AsyncDatabaseRepository):
    """A repository for models with is_blocked and unchecked_at."""

    async def save_check_result(
        self,
        record_id: int,
        *,
        is_blocked: bool,
        unchecked_at: datetime | None,
        **checked_text: str,
    ) -> bool:
        """Save the result if the record still has the checked text.

        checked_text maps the names of the checked columns to their values. Return True if saved.
        """
        result = await self.session.execute(
            update(self.model)
            .filter_by(id=record_id, **checked_text)
            .values(is_blocked=is_blocked, unchecked_at=unchecked_at)
            .execution_options(synchronize_session="fetch")
        )
        return result.rowcount == 1

    async def get_unchecked_ids(self, before: datetime, limit: int) -> list[int]:
        """Return ids of records unchecked since before this time, oldest first."""
        result = await self.session.execute(
            select(self.model.id)
            .where(self.model.unchecked_at < before)
            .order_by(self.model.unchecked_at)
            .limit(limit)
        )
        return list(result.scalars())
