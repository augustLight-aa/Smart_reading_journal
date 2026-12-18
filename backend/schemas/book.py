
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

BookStatus = Literal[
    "want_to_read",
    "reading",
    "read",
    "paused"
]


class BookCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(min_length=1, max_length=255)
    author: str = Field(min_length=1, max_length=255)
    genre: str | None = Field(default=None, max_length=100)
    pages: int | None = Field(default=None, gt=0)
    publication_year: int | None = Field(
        default=None,
        ge=1,
        le=2100
    )
    language: str | None = Field(default=None, max_length=50)
    cover_url: str | None = Field(default=None, max_length=1000)
    open_library_key: str | None = Field(default=None, max_length=100)

    status: BookStatus = "want_to_read"
    current_page: int = Field(default=0, ge=0)


class BookResponse(BaseModel):
    id: int
    title: str
    author: str
    genre: str | None
    pages: int | None
    publication_year: int | None
    language: str | None
    cover_url: str | None

    model_config = ConfigDict(from_attributes=True)


class UserBookResponse(BaseModel):
    id: int
    status: BookStatus
    current_page: int
    book: BookResponse

    model_config = ConfigDict(from_attributes=True)


class UserBookUpdate(BaseModel):
    status: BookStatus | None = None
    current_page: int | None = Field(default=None, ge=0)
