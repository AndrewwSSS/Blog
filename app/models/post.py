from datetime import datetime
from sqlalchemy import Integer, String, ForeignKey, Boolean, Text, Index, func, select, text
from sqlalchemy.orm import column_property, mapped_column, relationship, Mapped
from app.core.utils import utc_now
from app.db.base_model import BaseModel
from app.db.types import UTCDateTime
from app.models.comment import CommentDB
from app.models.user import UserDB


class PostDB(BaseModel):
    __tablename__ = "posts"
    __table_args__ = (
        Index(
            "ix_posts_unchecked",
            "unchecked_at",
            postgresql_where=text("unchecked_at IS NOT NULL"),
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    is_blocked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    date_posted: Mapped[datetime] = mapped_column(UTCDateTime, default=utc_now, nullable=False)
    # When the text started waiting for moderation; NULL once checked.
    unchecked_at: Mapped[datetime | None] = mapped_column(
        UTCDateTime, default=utc_now, nullable=True
    )
    owner_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=False, index=True
    )
    auto_replied_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)

    owner_username: Mapped[str] = column_property(
        select(UserDB.username)
        .where(UserDB.id == owner_id)
        .correlate_except(UserDB)
        .scalar_subquery()
    )
    # Blocked comments don't count.
    comments_count: Mapped[int] = column_property(
        select(func.count(CommentDB.id))
        .where(CommentDB.post_id == id, CommentDB.is_blocked.is_(False))
        .correlate_except(CommentDB)
        .scalar_subquery()
    )

    owner: Mapped["UserDB"] = relationship("UserDB", back_populates="posts")
    comments: Mapped[list["CommentDB"]] = relationship(
        "CommentDB",
        back_populates="post",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    def __repr__(self) -> str:
        return (
            f"<PostDB(id={self.id}, "
            f"title={self.title}, "
            f"owner_id={self.owner_id}, "
            f"is_blocked={self.is_blocked})>"
        )
