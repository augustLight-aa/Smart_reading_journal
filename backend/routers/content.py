import sqlite3

from fastapi import APIRouter, Depends, HTTPException

from backend.database import get_db
from backend.dependencies import get_current_user
from backend.schemas.note import NoteCreate, NoteResponse
from backend.schemas.review import ReviewCreate, ReviewResponse, ReviewUpdate

router = APIRouter(prefix="/api/content", tags=["Notes and Reviews"])


def check_user_book(db, user_id, user_book_id):
    row = db.execute(
        "SELECT id FROM user_books WHERE id = ? AND user_id = ?",
        (user_book_id, user_id)
    ).fetchone()

    if row is None:
        raise HTTPException(status_code=404, detail="Book not found")


def get_user_note_or_404(db, note_id, user_id):
    note = db.execute(
        """
        SELECT n.*
        FROM notes n
        JOIN user_books ub ON ub.id = n.user_book_id
        WHERE n.id = ? AND ub.user_id = ?
        """,
        (note_id, user_id)
    ).fetchone()

    if note is None:
        raise HTTPException(status_code=404, detail="Note not found")

    return note


def get_user_review_or_404(db, user_book_id, user_id):
    check_user_book(db, user_id, user_book_id)

    review = db.execute(
        "SELECT * FROM reviews WHERE user_book_id = ?",
        (user_book_id,)
    ).fetchone()

    if review is None:
        raise HTTPException(status_code=404, detail="Review not found")

    return review


@router.get("/book/{user_book_id}/notes", response_model=list[NoteResponse])
def read_notes(
    user_book_id: int,
    db: sqlite3.Connection = Depends(get_db),
    current_user=Depends(get_current_user)
):
    check_user_book(db, current_user["id"], user_book_id)

    rows = db.execute(
        "SELECT * FROM notes WHERE user_book_id = ? ORDER BY created_at DESC",
        (user_book_id,)
    ).fetchall()

    return [dict(row) for row in rows]


@router.post("/book/{user_book_id}/notes", response_model=NoteResponse, status_code=201)
def create_note(
    user_book_id: int,
    note_data: NoteCreate,
    db: sqlite3.Connection = Depends(get_db),
    current_user=Depends(get_current_user)
):
    check_user_book(db, current_user["id"], user_book_id)

    cursor = db.execute(
        """
        INSERT INTO notes (user_book_id, note_type, content, created_at)
        VALUES (?, ?, ?, CURRENT_TIMESTAMP)
        """,
        (user_book_id, note_data.note_type, note_data.content)
    )

    note = db.execute(
        "SELECT * FROM notes WHERE id = ?",
        (cursor.lastrowid,)
    ).fetchone()

    return dict(note)


@router.delete("/notes/{note_id}")
def remove_note(
    note_id: int,
    db: sqlite3.Connection = Depends(get_db),
    current_user=Depends(get_current_user)
):
    get_user_note_or_404(db, note_id, current_user["id"])

    db.execute("DELETE FROM notes WHERE id = ?", (note_id,))
    return {"message": "Note deleted"}


@router.get("/book/{user_book_id}/review", response_model=ReviewResponse)
def read_review(
    user_book_id: int,
    db: sqlite3.Connection = Depends(get_db),
    current_user=Depends(get_current_user)
):
    return dict(get_user_review_or_404(db, user_book_id, current_user["id"]))


@router.post("/book/{user_book_id}/review", response_model=ReviewResponse, status_code=201)
def create_review(
    user_book_id: int,
    review_data: ReviewCreate,
    db: sqlite3.Connection = Depends(get_db),
    current_user=Depends(get_current_user)
):
    check_user_book(db, current_user["id"], user_book_id)

    existing = db.execute(
        "SELECT id FROM reviews WHERE user_book_id = ?",
        (user_book_id,)
    ).fetchone()

    if existing:
        raise HTTPException(status_code=400, detail="You have already reviewed this book")

    cursor = db.execute(
        """
        INSERT INTO reviews (user_book_id, rating, review_text, created_at)
        VALUES (?, ?, ?, CURRENT_TIMESTAMP)
        """,
        (user_book_id, review_data.rating, review_data.review_text)
    )

    review = db.execute(
        "SELECT * FROM reviews WHERE id = ?",
        (cursor.lastrowid,)
    ).fetchone()

    return dict(review)


@router.patch("/book/{user_book_id}/review", response_model=ReviewResponse)
def edit_review(
    user_book_id: int,
    review_data: ReviewUpdate,
    db: sqlite3.Connection = Depends(get_db),
    current_user=Depends(get_current_user)
):
    review = get_user_review_or_404(db, user_book_id, current_user["id"])
    changes = review_data.model_dump(exclude_unset=True)

    rating = changes.get("rating", review["rating"])
    review_text = changes.get("review_text", review["review_text"])

    db.execute(
        "UPDATE reviews SET rating = ?, review_text = ? WHERE id = ?",
        (rating, review_text, review["id"])
    )

    updated = db.execute(
        "SELECT * FROM reviews WHERE id = ?",
        (review["id"],)
    ).fetchone()

    return dict(updated)


@router.delete("/book/{user_book_id}/review")
def remove_review(
    user_book_id: int,
    db: sqlite3.Connection = Depends(get_db),
    current_user=Depends(get_current_user)
):
    review = get_user_review_or_404(db, user_book_id, current_user["id"])

    db.execute("DELETE FROM reviews WHERE id = ?", (review["id"],))
    return {"message": "Review deleted"}
