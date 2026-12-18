
import sqlite3

from fastapi import APIRouter, Depends, HTTPException, status

from backend.database import get_db
from backend.dependencies import get_current_user
from backend.schemas.goal import GoalCreate, GoalProgressResponse

router = APIRouter(
    prefix="/api/goals",
    tags=["Reading Goals"]
)


def calculate_goal_progress(db, goal):
    completed_books = db.execute(
        """
        SELECT COUNT(*) AS total
        FROM user_books
        WHERE user_id = ?
          AND status = 'read'
          AND date_finished BETWEEN ? AND ?
        """,
        (
            goal["user_id"],
            goal["start_date"],
            goal["end_date"]
        )
    ).fetchone()["total"]

    pages_read = db.execute(
        """
        SELECT COALESCE(SUM(rs.pages_read), 0) AS total
        FROM reading_sessions rs
        JOIN user_books ub ON ub.id = rs.user_book_id
        WHERE ub.user_id = ?
          AND rs.session_date BETWEEN ? AND ?
        """,
        (
            goal["user_id"],
            goal["start_date"],
            goal["end_date"]
        )
    ).fetchone()["total"]

    target_books = goal["target_books"]
    target_pages = goal["target_pages"]

    books_progress = (
        round(completed_books / target_books * 100, 2)
        if target_books > 0 else 0
    )

    pages_progress = (
        round(pages_read / target_pages * 100, 2)
        if target_pages > 0 else 0
    )

    return {
        "id": goal["id"],
        "title": goal["title"],
        "period": goal["period"],
        "target_books": target_books,
        "target_pages": target_pages,
        "start_date": goal["start_date"],
        "end_date": goal["end_date"],
        "completed_books": completed_books,
        "pages_read": pages_read,
        "books_progress": books_progress,
        "pages_progress": pages_progress
    }


@router.get("/", response_model=list[GoalProgressResponse])
def read_goals(
    db: sqlite3.Connection = Depends(get_db),
    current_user=Depends(get_current_user)
):
    rows = db.execute(
        """
        SELECT *
        FROM reading_goals
        WHERE user_id = ?
        ORDER BY start_date DESC
        """,
        (current_user["id"],)
    ).fetchall()

    return [
        calculate_goal_progress(db, dict(row))
        for row in rows
    ]


@router.post(
    "/",
    response_model=GoalProgressResponse,
    status_code=status.HTTP_201_CREATED
)
def create_goal(
    goal_data: GoalCreate,
    db: sqlite3.Connection = Depends(get_db),
    current_user=Depends(get_current_user)
):
    data = goal_data.model_dump()

    cursor = db.execute(
        """
        INSERT INTO reading_goals (
            user_id,
            title,
            period,
            target_books,
            target_pages,
            start_date,
            end_date
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            current_user["id"],
            data["title"],
            data["period"],
            data["target_books"],
            data["target_pages"],
            data["start_date"].isoformat(),
            data["end_date"].isoformat()
        )
    )

    goal = db.execute(
        "SELECT * FROM reading_goals WHERE id = ?",
        (cursor.lastrowid,)
    ).fetchone()

    return calculate_goal_progress(db, dict(goal))


@router.delete("/{goal_id}")
def delete_goal(
    goal_id: int,
    db: sqlite3.Connection = Depends(get_db),
    current_user=Depends(get_current_user)
):
    goal = db.execute(
        """
        SELECT id
        FROM reading_goals
        WHERE id = ? AND user_id = ?
        """,
        (goal_id, current_user["id"])
    ).fetchone()

    if goal is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Goal not found"
        )

    db.execute(
        "DELETE FROM reading_goals WHERE id = ?",
        (goal_id,)
    )

    return {"message": "Goal deleted"}
