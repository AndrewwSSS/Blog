from datetime import datetime
from typing import ClassVar, List

from pydantic import BaseModel, Field, model_validator
from pydantic import ConfigDict

from app.schemas.types import UTCDatetime


COMMENT_MAX_LENGTH = 2_000


class CommentCreate(BaseModel):
    content: str = Field(min_length=1, max_length=COMMENT_MAX_LENGTH)
    post_id: int


class CommentRead(BaseModel):
    id: int
    content: str
    post_id: int
    owner_id: int
    owner_username: str
    date_posted: datetime
    is_blocked: bool
    is_auto_reply: bool

    model_config: ClassVar[ConfigDict] = ConfigDict(
        from_attributes=True,
    )


class CommentUpdate(BaseModel):
    content: str = Field(min_length=1, max_length=COMMENT_MAX_LENGTH)


class CommentInDB(BaseModel):
    id: int
    content: str
    owner_id: int
    owner_username: str
    date_posted: datetime
    is_blocked: bool
    is_auto_reply: bool
    post_id: int

    model_config: ClassVar[ConfigDict] = ConfigDict(
        from_attributes=True,
    )


class CommentFilterParams(BaseModel):
    page: int = Field(default=1, ge=1)
    limit: int = Field(default=5, ge=1, le=100)
    date_from: UTCDatetime | None = None
    date_to: UTCDatetime | None = None
    owner_id: int | None = Field(None, ge=1)
    post_id: int | None = Field(None, ge=1)

    @model_validator(mode="after")
    def check_date_range(self):
        if self.date_from and self.date_to and self.date_from > self.date_to:
            raise ValueError("date_from must be earlier than or equal to date_to.")
        return self


class PaginatedComments(BaseModel):
    items: List[CommentRead]
    total_pages: int
    current_page: int
    limit: int


class PostCommentRead(BaseModel):
    """A comment in the discussion of a post; a blocked one has no text and no author."""

    id: int
    content: str | None
    post_id: int
    owner_id: int | None
    owner_username: str | None
    date_posted: datetime
    is_blocked: bool
    is_auto_reply: bool

    @classmethod
    def from_comment(cls, comment: CommentInDB) -> "PostCommentRead":
        if not comment.is_blocked:
            return cls(**comment.model_dump())
        return cls(
            id=comment.id,
            content=None,
            post_id=comment.post_id,
            owner_id=None,
            owner_username=None,
            date_posted=comment.date_posted,
            is_blocked=True,
            # True would show that the author of the post wrote the comment.
            is_auto_reply=False,
        )


class PaginatedPostComments(BaseModel):
    items: List[PostCommentRead]
    total_pages: int
    current_page: int
    limit: int
