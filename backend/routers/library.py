
import sqlite3
from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query

from backend.database import get_db
from backend.dependencies import get_current_user
from backend.schemas.book import BookCreate, UserBookResponse, UserBookUpdate

router = APIRouter(prefix="/api/library", tags=["Personal Library"])


def get_owned_book_or_404(db, user_id, user_book_id):
    row = db.execute(
        """
        SELECT ub.*, b.id AS b_id, b.title, b.author, b.genre,
               b.pages, b.publication_year, b.language, b.cover_url
        FROM user_books ub
        JOIN books b ON b.id = ub.book_id
        WHERE ub.id = ? AND ub.user_id = ?
        """,
        (user_book_id, user_id)
    ).fetchone()

    if row is None:
        raise HTTPException(
            status_code=404,
            detail="Book not found in your library"
        )

    return row


def format_user_book(row):
    return {
        "id": row["id"],
        "status": row["status"],
        "current_page": row["current_page"],
        "book": {
            "id": row["b_id"],
            "title": row["title"],
            "author": row["author"],
            "genre": row["genre"],
            "pages": row["pages"],
            "publication_year": row["publication_year"],
            "language": row["language"],
            "cover_url": row["cover_url"]
        }
    }


@router.get("/", response_model=list[UserBookResponse])
def read_library(
    book_status: Literal["want_to_read", "reading", "read", "paused"] | None = None,
    search: str | None = Query(default=None, max_length=100),
    db: sqlite3.Connection = Depends(get_db),
    current_user=Depends(get_current_user)
):
    query = """
        SELECT ub.*, b.id AS b_id, b.title, b.author, b.genre,
               b.pages, b.publication_year, b.language, b.cover_url
        FROM user_books ub
        JOIN books b ON b.id = ub.book_id
        WHERE ub.user_id = ?
    """
    params = [current_user["id"]]

    if book_status:
        query += " AND ub.status = ?"
        params.append(book_status)

    if search and search.strip():
        query += " AND (LOWER(b.title) LIKE LOWER(?) OR LOWER(b.author) LIKE LOWER(?))"
        pattern = f"%{search.strip()}%"
        params.extend([pattern, pattern])

    query += " ORDER BY ub.date_added DESC"

    rows = db.execute(query, params).fetchall()
    return [format_user_book(row) for row in rows]


@router.post("/", response_model=UserBookResponse, status_code=201)
def create_library_book(
    book_data: BookCreate,
    db: sqlite3.Connection = Depends(get_db),
    current_user=Depends(get_current_user)
):
    data = book_data.model_dump()

    book = None

    if data["open_library_key"]:
        book = db.execute(
            "SELECT * FROM books WHERE open_library_key = ?",
            (data["open_library_key"],)
        ).fetchone()

    if book is None:
        book = db.execute(
            """
            SELECT * FROM books
            WHERE LOWER(title) = LOWER(?) AND LOWER(author) = LOWER(?)
            """,
            (data["title"], data["author"])
        ).fetchone()

    if book is None:
        cursor = db.execute(
            """
            INSERT INTO books (
                title, author, genre, pages, publication_year,
                language, cover_url, open_library_key
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data["title"], data["author"], data["genre"],
                data["pages"], data["publication_year"], data["language"],
                data["cover_url"], data["open_library_key"]
            )
        )
        book_id = cursor.lastrowid
    else:
        book_id = book["id"]

    existing = db.execute(
        "SELECT id FROM user_books WHERE user_id = ? AND book_id = ?",
        (current_user["id"], book_id)
    ).fetchone()

    if existing:
        raise HTTPException(status_code=400, detail="This book is already in your library")

    if data["pages"] is not None and data["current_page"] > data["pages"]:
        raise HTTPException(status_code=400, detail="Current page cannot exceed total pages")

    cursor = db.execute(
        """
        INSERT INTO user_books (
            user_id, book_id, status, current_page, date_added
        )
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            current_user["id"], book_id, data["status"],
            data["current_page"], date.today().isoformat()
        )
    )

    row = get_owned_book_or_404(db, current_user["id"], cursor.lastrowid)
    return format_user_book(row)


@router.get("/{user_book_id}", response_model=UserBookResponse)
def read_library_book(
    user_book_id: int,
    db: sqlite3.Connection = Depends(get_db),
    current_user=Depends(get_current_user)
):
    row = get_owned_book_or_404(db, current_user["id"], user_book_id)
    return format_user_book(row)


@router.patch("/{user_book_id}", response_model=UserBookResponse)
def edit_library_book(
    user_book_id: int,
    update_data: UserBookUpdate,
    db: sqlite3.Connection = Depends(get_db),
    current_user=Depends(get_current_user)
):
    row = get_owned_book_or_404(db, current_user["id"], user_book_id)
    changes = update_data.model_dump(exclude_unset=True)

    status_value = changes.get("status", row["status"])
    current_page = changes.get("current_page", row["current_page"])

    if current_page is None:
        current_page = row["current_page"]

    if row["pages"] is not None and current_page > row["pages"]:
        raise HTTPException(status_code=400, detail="Current page cannot exceed total pages")

    date_started = None
    date_finished = None

    if status_value in ("reading", "read"):
        date_started = date.today().isoformat() if not row["date_started"] else row["date_started"]

    if status_value == "read":
        date_finished = date.today().isoformat()
    elif row["status"] == "read":
        date_finished = None

    db.execute(
        """
        UPDATE user_books
        SET status = ?, current_page = ?,
            date_started = COALESCE(?, date_started),
            date_finished = ?
        WHERE id = ?
        """,
        (status_value, current_page, date_started, date_finished, user_book_id)
    )

    updated = get_owned_book_or_404(db, current_user["id"], user_book_id)
    return format_user_book(updated)


@router.delete("/{user_book_id}")
def remove_library_book(
    user_book_id: int,
    db: sqlite3.Connection = Depends(get_db),
    current_user=Depends(get_current_user)
):
    get_owned_book_or_404(db, current_user["id"], user_book_id)

    db.execute(
        "DELETE FROM user_books WHERE id = ?",
        (user_book_id,)
    )

    return {"message": "Book removed from your library"}
