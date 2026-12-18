import sqlite3

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm

from backend.database import get_db
from backend.dependencies import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from backend.schemas.user import Token, UserCreate, UserResponse

router = APIRouter(
    prefix="/api/auth",
    tags=["Authentication"]
)


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED
)
def register(
    user_data: UserCreate,
    db: sqlite3.Connection = Depends(get_db)
):
    existing_username = db.execute(
        "SELECT id FROM users WHERE username = ?",
        (user_data.username,)
    ).fetchone()

    if existing_username is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username already registered"
        )

    existing_email = db.execute(
        "SELECT id FROM users WHERE email = ?",
        (user_data.email,)
    ).fetchone()

    if existing_email is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered"
        )

    try:
        cursor = db.execute(
            """
            INSERT INTO users (username, email, password_hash, created_at)
            VALUES (?, ?, ?, CURRENT_TIMESTAMP)
            """,
            (
                user_data.username,
                user_data.email,
                hash_password(user_data.password)
            )
        )

        user = db.execute(
            "SELECT id, username, email FROM users WHERE id = ?",
            (cursor.lastrowid,)
        ).fetchone()

        db.commit()

        return dict(user)

    except sqlite3.IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username or email already registered"
        )


@router.post(
    "/login",
    response_model=Token
)
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: sqlite3.Connection = Depends(get_db)
):
    user = db.execute(
        "SELECT * FROM users WHERE username = ?",
        (form_data.username,)
    ).fetchone()

    if user is None or not verify_password(
        form_data.password,
        user["password_hash"]
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"}
        )

    access_token = create_access_token(user["id"])

    return {
        "access_token": access_token,
        "token_type": "bearer"
    }


@router.get(
    "/me",
    response_model=UserResponse
)
def get_my_profile(
    current_user: sqlite3.Row = Depends(get_current_user)
):
    return dict(current_user)
