from datetime import datetime
from typing import ClassVar, List

from pydantic import BaseModel, model_validator, Field
from pydantic import ConfigDict

from app.schemas.types import UTCDatetime


TITLE_MAX_LENGTH = 200
CONTENT_MAX_LENGTH = 20_000


class Post(BaseModel):
    title: str = Field(min_length=1, max_length=TITLE_MAX_LENGTH)
    content: str = Field(min_length=1, max_length=CONTENT_MAX_LENGTH)

    model_config: ClassVar[ConfigDict] = ConfigDict(
        from_attributes=True,
    )


class PostRead(BaseModel):
    """A post as the API returns it."""

    title: str
    content: str
    id: int
    owner_id: int
    owner_username: str
    comments_count: int
    date_posted: datetime

    model_config: ClassVar[ConfigDict] = ConfigDict(
        from_attributes=True,
    )


class PostUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=TITLE_MAX_LENGTH)
    content: str | None = Field(default=None, min_length=1, max_length=CONTENT_MAX_LENGTH)

    @model_validator(mode="after")
    def check_at_least_one_field(self):
        if not (self.title or self.content):
            raise ValueError("At least one of 'title' or 'content' must be set.")
        return self


class PostInDB(BaseModel):
    id: int
    owner_id: int
    owner_username: str
    comments_count: int
    date_posted: datetime
    is_blocked: bool
    title: str
    content: str
    auto_replied_at: datetime | None = None

    model_config: ClassVar[ConfigDict] = ConfigDict(
        from_attributes=True,
    )


class PaginatedPosts(BaseModel):
    items: List[PostRead]
    total_pages: int
    current_page: int
    limit: int


class PostFilterParams(BaseModel):
    page: int = Field(default=1, ge=1)
    limit: int = Field(default=5, ge=1, le=100)
    owner_id: int | None = Field(default=None, ge=1)
    date_from: UTCDatetime | None = None
    date_to: UTCDatetime | None = None

    @model_validator(mode="after")
    def check_date_range(self):
        if self.date_from and self.date_to and self.date_from > self.date_to:
            raise ValueError("date_from must be earlier than or equal to date_to.")
        return self
