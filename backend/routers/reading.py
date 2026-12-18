
import sqlite3

from fastapi import APIRouter, Depends, HTTPException

from backend.database import get_db
from backend.dependencies import get_current_user
from backend.schemas.reading_session import (
    ReadingSessionCreate,
    ReadingSessionResponse,
    ReadingSessionUpdate,
)

router = APIRouter(
    prefix="/api/reading",
    tags=["Reading Journal"]
)


def get_user_book_or_404(db, user_id, user_book_id):
    row = db.execute(
        """
        SELECT ub.*, b.pages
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


def get_user_session_or_404(db, session_id, user_id):
    row = db.execute(
        """
        SELECT rs.*
        FROM reading_sessions rs
        JOIN user_books ub ON ub.id = rs.user_book_id
        WHERE rs.id = ? AND ub.user_id = ?
        """,
        (session_id, user_id)
    ).fetchone()

    if row is None:
        raise HTTPException(
            status_code=404,
            detail="Session not found"
        )

    return row


def update_book_progress(db, user_book_id):
    book = db.execute(
        """
        SELECT ub.status, b.pages
        FROM user_books ub
        JOIN books b ON b.id = ub.book_id
        WHERE ub.id = ?
        """,
        (user_book_id,)
    ).fetchone()

    if book is None:
        return

    total_pages = book["pages"]

    sessions = db.execute(
        """
        SELECT
            COALESCE(SUM(pages_read), 0) AS pages_read,
            MAX(session_date) AS last_session_date
        FROM reading_sessions
        WHERE user_book_id = ?
        """,
        (user_book_id,)
    ).fetchone()

    current_page = sessions["pages_read"]

    if total_pages is not None and current_page > total_pages:
        raise HTTPException(
            status_code=400,
            detail="Reading progress cannot exceed total pages"
        )

    if current_page == 0:
        new_status = "want_to_read"
        date_finished = None

    elif total_pages is not None and current_page >= total_pages:
        new_status = "read"
        date_finished = sessions["last_session_date"]

    else:
        new_status = "reading"
        date_finished = None

    db.execute(
        """
        UPDATE user_books
        SET current_page = ?,
            status = ?,
            date_finished = ?
        WHERE id = ?
        """,
        (
            current_page,
            new_status,
            date_finished,
            user_book_id
        )
    )


@router.get(
    "/",
    response_model=list[ReadingSessionResponse]
)
def read_all_sessions(
    db: sqlite3.Connection = Depends(get_db),
    current_user=Depends(get_current_user)
):
    rows = db.execute(
        """
        SELECT rs.*
        FROM reading_sessions rs
        JOIN user_books ub ON ub.id = rs.user_book_id
        WHERE ub.user_id = ?
        ORDER BY rs.session_date DESC
        """,
        (current_user["id"],)
    ).fetchall()

    return [dict(row) for row in rows]


@router.get(
    "/book/{user_book_id}",
    response_model=list[ReadingSessionResponse]
)
def read_book_sessions(
    user_book_id: int,
    db: sqlite3.Connection = Depends(get_db),
    current_user=Depends(get_current_user)
):
    get_user_book_or_404(
        db,
        current_user["id"],
        user_book_id
    )

    rows = db.execute(
        """
        SELECT *
        FROM reading_sessions
        WHERE user_book_id = ?
        ORDER BY session_date DESC
        """,
        (user_book_id,)
    ).fetchall()

    return [dict(row) for row in rows]


@router.post(
    "/book/{user_book_id}",
    response_model=ReadingSessionResponse,
    status_code=201
)
def create_session(
    user_book_id: int,
    session_data: ReadingSessionCreate,
    db: sqlite3.Connection = Depends(get_db),
    current_user=Depends(get_current_user)
):
    get_user_book_or_404(
        db,
        current_user["id"],
        user_book_id
    )

    data = session_data.model_dump()

    cursor = db.execute(
        """
        INSERT INTO reading_sessions (
            user_book_id,
            session_date,
            duration_minutes,
            pages_read,
            comment
        )
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            user_book_id,
            data["session_date"].isoformat(),
            data["duration_minutes"],
            data["pages_read"],
            data["comment"]
        )
    )

    update_book_progress(db, user_book_id)

    row = db.execute(
        "SELECT * FROM reading_sessions WHERE id = ?",
        (cursor.lastrowid,)
    ).fetchone()

    return dict(row)


@router.patch(
    "/{session_id}",
    response_model=ReadingSessionResponse
)
def edit_session(
    session_id: int,
    update_data: ReadingSessionUpdate,
    db: sqlite3.Connection = Depends(get_db),
    current_user=Depends(get_current_user)
):
    session = get_user_session_or_404(
        db,
        session_id,
        current_user["id"]
    )

    changes = update_data.model_dump(exclude_unset=True)

    if not changes:
        raise HTTPException(
            status_code=400,
            detail="No changes provided"
        )

    for field in ("duration_minutes", "pages_read"):
        if field in changes and changes[field] is None:
            raise HTTPException(
                status_code=400,
                detail=f"{field} cannot be null"
            )

    get_user_book_or_404(
        db,
        current_user["id"],
        session["user_book_id"]
    )

    allowed_fields = {
        "session_date",
        "duration_minutes",
        "pages_read",
        "comment"
    }

    for field, value in changes.items():
        if field not in allowed_fields:
            continue

        if field == "session_date" and value is not None:
            value = value.isoformat()

        db.execute(
            f"UPDATE reading_sessions SET {field} = ? WHERE id = ?",
            (value, session_id)
        )

    update_book_progress(db, session["user_book_id"])

    updated = db.execute(
        "SELECT * FROM reading_sessions WHERE id = ?",
        (session_id,)
    ).fetchone()

    return dict(updated)


@router.delete("/{session_id}")
def remove_session(
    session_id: int,
    db: sqlite3.Connection = Depends(get_db),
    current_user=Depends(get_current_user)
):
    session = get_user_session_or_404(
        db,
        session_id,
        current_user["id"]
    )

    db.execute(
        "DELETE FROM reading_sessions WHERE id = ?",
        (session_id,)
    )

    update_book_progress(db, session["user_book_id"])

    return {"message": "Reading session deleted"}
