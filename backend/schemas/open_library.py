
from pydantic import BaseModel


class OpenLibraryBook(BaseModel):
    open_library_key: str
    title: str
    author: str
    publication_year: int | None = None
    pages: int | None = None
    genre: str | None = None
    language: str | None = None
    cover_url: str | None = None


class OpenLibrarySearchResponse(BaseModel):
    total: int
    results: list[OpenLibraryBook]
