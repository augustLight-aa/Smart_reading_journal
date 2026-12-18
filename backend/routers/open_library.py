from fastapi import APIRouter, Query

from backend.schemas.open_library import OpenLibrarySearchResponse
from backend.services.open_library_service import search_books

router = APIRouter(
    prefix="/api/open-library",
    tags=["Open Library"]
)


@router.get(
    "/search",
    response_model=OpenLibrarySearchResponse
)
def search_external_books(
    title: str | None = Query(
        default=None,
        min_length=1,
        max_length=200
    ),
    author: str | None = Query(
        default=None,
        min_length=1,
        max_length=100
    ),
    limit: int = Query(
        default=10,
        ge=1,
        le=20
    )
) -> OpenLibrarySearchResponse:
    """Ищет книги во внешнем каталоге Open Library."""
    return search_books(
        title=title,
        author=author,
        limit=limit
    )