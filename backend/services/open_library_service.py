
import httpx
from fastapi import HTTPException

from backend.schemas.open_library import OpenLibraryBook, OpenLibrarySearchResponse

OPEN_LIBRARY_URL = "https://openlibrary.org/search.json"


def search_books(
    title: str | None = None,
    author: str | None = None,
    limit: int = 10
) -> OpenLibrarySearchResponse:
    title = title.strip() if title else None
    author = author.strip() if author else None

    if not title and not author:
        raise HTTPException(
            status_code=400,
            detail="Enter a book title or author"
        )

    if not 1 <= limit <= 20:
        raise HTTPException(
            status_code=400,
            detail="Limit must be between 1 and 20"
        )

    params = {
        "limit": limit,
        "fields": (
            "key,title,author_name,first_publish_year,"
            "number_of_pages_median,cover_i,language,subject"
        )
    }

    if title:
        params["title"] = title

    if author:
        params["author"] = author

    try:
        with httpx.Client(timeout=15) as client:
            response = client.get(
                OPEN_LIBRARY_URL,
                params=params
            )

            response.raise_for_status()
            data = response.json()

    except httpx.TimeoutException:
        raise HTTPException(
            status_code=504,
            detail="Open Library request timed out"
        )

    except httpx.HTTPStatusError:
        raise HTTPException(
            status_code=502,
            detail="Open Library returned an error"
        )

    except httpx.RequestError:
        raise HTTPException(
            status_code=503,
            detail="Could not connect to Open Library"
        )

    except ValueError:
        raise HTTPException(
            status_code=502,
            detail="Open Library returned invalid JSON"
        )

    results = []

    for item in data.get("docs", []):
        authors = item.get("author_name", [])
        author_name = (
            ", ".join(authors)
            if authors
            else "Unknown author"
        )

        subjects = item.get("subject", [])
        genre = subjects[0] if subjects else None

        languages = item.get("language", [])
        language = languages[0] if languages else None

        cover_id = item.get("cover_i")
        cover_url = None

        if cover_id:
            cover_url = (
                f"https://covers.openlibrary.org/b/id/{cover_id}-M.jpg"
            )

        book = OpenLibraryBook(
            open_library_key=item.get("key", ""),
            title=item.get("title", "Unknown title"),
            author=author_name,
            publication_year=item.get("first_publish_year"),
            pages=item.get("number_of_pages_median"),
            genre=genre,
            language=language,
            cover_url=cover_url
        )

        results.append(book)

    return OpenLibrarySearchResponse(
        total=data.get(
            "num_found",
            data.get("numFound", len(results))
        ),
        results=results
    )
