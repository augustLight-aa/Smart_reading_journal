
import sqlite3
from datetime import date

from fastapi import APIRouter, Depends

from backend.database import get_db
from backend.dependencies import get_current_user
from backend.schemas.statistics import ReadingStatistics

router = APIRouter(prefix="/api/statistics", tags=["Reading Statistics"])


@router.get("/", response_model=ReadingStatistics)
def read_statistics(
    db: sqlite3.Connection = Depends(get_db),
    current_user=Depends(get_current_user)
):
    user_id = current_user["id"]

    status_rows = db.execute(
        """
        SELECT status, COUNT(*) AS total
        FROM user_books
        WHERE user_id = ?
        GROUP BY status
        """,
        (user_id,)
    ).fetchall()

    books_by_status = {row["status"]: row["total"] for row in status_rows}

    totals = db.execute(
        """
        SELECT
            COALESCE(SUM(rs.pages_read), 0) AS pages,
            COALESCE(SUM(rs.duration_minutes), 0) AS minutes
        FROM reading_sessions rs
        JOIN user_books ub ON ub.id = rs.user_book_id
        WHERE ub.user_id = ?
        """,
        (user_id,)
    ).fetchone()

    rating = db.execute(
        """
        SELECT AVG(r.rating) AS average
        FROM reviews r
        JOIN user_books ub ON ub.id = r.user_book_id
        WHERE ub.user_id = ?
        """,
        (user_id,)
    ).fetchone()["average"]

    if rating is not None:
        rating = round(float(rating), 2)

    genre_rows = db.execute(
        """
        SELECT b.genre, COUNT(ub.id) AS books_count
        FROM user_books ub
        JOIN books b ON b.id = ub.book_id
        WHERE ub.user_id = ?
        GROUP BY b.genre
        ORDER BY books_count DESC
        """,
        (user_id,)
    ).fetchall()

    genres = [
        {
            "genre": row["genre"] or "Не указан",
            "books_count": row["books_count"]
        }
        for row in genre_rows
    ]

    monthly_rows = db.execute(
        """
        SELECT
            strftime('%Y-%m', rs.session_date) AS month,
            COALESCE(SUM(rs.pages_read), 0) AS pages_read,
            COALESCE(SUM(rs.duration_minutes), 0) AS reading_minutes
        FROM reading_sessions rs
        JOIN user_books ub ON ub.id = rs.user_book_id
        WHERE ub.user_id = ?
        GROUP BY month
        """,
        (user_id,)
    ).fetchall()

    monthly_data = {
        row["month"]: {
            "pages_read": row["pages_read"],
            "reading_minutes": row["reading_minutes"]
        }
        for row in monthly_rows if row["month"] is not None
    }

    today = date.today()
    monthly_activity = []

    for offset in range(11, -1, -1):
        month_number = today.month - offset
        year = today.year

        while month_number <= 0:
            month_number += 12
            year -= 1

        month_key = f"{year}-{month_number:02d}"
        values = monthly_data.get(
            month_key,
            {"pages_read": 0, "reading_minutes": 0}
        )

        monthly_activity.append({
            "month": month_key,
            **values
        })

    return {
        "total_books": sum(books_by_status.values()),
        "completed_books": books_by_status.get("read", 0),
        "currently_reading": books_by_status.get("reading", 0),
        "want_to_read": books_by_status.get("want_to_read", 0),
        "paused": books_by_status.get("paused", 0),
        "total_pages_read": totals["pages"],
        "total_reading_minutes": totals["minutes"],
        "average_rating": rating,
        "genres": genres,
        "monthly_activity": monthly_activity
    }
