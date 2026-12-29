from datetime import datetime
from sqlalchemy import Integer, ForeignKey, Boolean, Text, Index, false, select, text
from sqlalchemy.orm import column_property, mapped_column
from sqlalchemy.orm import relationship, Mapped
from typing import TYPE_CHECKING
from app.core.utils import utc_now
from app.db.base_model import BaseModel
from app.db.types import UTCDateTime
from app.models.user import UserDB


if TYPE_CHECKING:
    from app.models.post import PostDB


class CommentDB(BaseModel):
    __tablename__ = "comments"
    __table_args__ = (
        Index(
            "ix_comments_unchecked",
            "unchecked_at",
            postgresql_where=text("unchecked_at IS NOT NULL"),
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    owner_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=False, index=True
    )
    is_blocked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    post_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("posts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    date_posted: Mapped[datetime] = mapped_column(UTCDateTime, default=utc_now, nullable=False)
    # When the text started waiting for moderation; NULL once checked.
    unchecked_at: Mapped[datetime | None] = mapped_column(
        UTCDateTime, default=utc_now, nullable=True
    )

    is_auto_reply: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default=false(), nullable=False
    )

    owner_username: Mapped[str] = column_property(
        select(UserDB.username)
        .where(UserDB.id == owner_id)
        .correlate_except(UserDB)
        .scalar_subquery()
    )

    owner: Mapped["UserDB"] = relationship("UserDB", back_populates="comments")
    post: Mapped["PostDB"] = relationship("PostDB", back_populates="comments")

    def __repr__(self) -> str:
        return (
            f"<CommentDB(id={self.id}, "
            f"owner_id={self.owner_id}, "
            f"post_id={self.post_id}, "
            f"is_blocked={self.is_blocked})>"
        )
