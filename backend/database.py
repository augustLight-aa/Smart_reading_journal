import sqlite3
from collections.abc import Generator
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATABASE_PATH = BASE_DIR / "smart_reading_journal.db"


def get_db() -> Generator[sqlite3.Connection, None, None]:
    connection = sqlite3.connect(
        DATABASE_PATH,
        check_same_thread=False
    )
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def create_tables() -> None:
    connection = sqlite3.connect(DATABASE_PATH)
    connection.execute("PRAGMA foreign_keys = ON")

    try:
        connection.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER NOT NULL PRIMARY KEY,
                username VARCHAR(50) NOT NULL UNIQUE,
                email VARCHAR(150) NOT NULL UNIQUE,
                password_hash VARCHAR(255) NOT NULL,
                created_at DATETIME NOT NULL
            );

            CREATE TABLE IF NOT EXISTS books (
                id INTEGER NOT NULL PRIMARY KEY,
                title VARCHAR(255) NOT NULL,
                author VARCHAR(255) NOT NULL,
                genre VARCHAR(100),
                pages INTEGER,
                publication_year INTEGER,
                language VARCHAR(50),
                cover_url VARCHAR(500),
                open_library_key VARCHAR(100) UNIQUE
            );

            CREATE TABLE IF NOT EXISTS user_books (
                id INTEGER NOT NULL PRIMARY KEY,
                user_id INTEGER NOT NULL,
                book_id INTEGER NOT NULL,
                status VARCHAR(30) NOT NULL,
                current_page INTEGER NOT NULL,
                date_added DATE NOT NULL,
                date_started DATE,
                date_finished DATE,
                CONSTRAINT unique_user_book
                    UNIQUE (user_id, book_id),
                CONSTRAINT valid_book_status CHECK (
                    status IN (
                        'want_to_read',
                        'reading',
                        'read',
                        'paused'
                    )
                ),
                CONSTRAINT nonnegative_current_page
                    CHECK (current_page >= 0),
                FOREIGN KEY (user_id)
                    REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (book_id)
                    REFERENCES books(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS reading_goals (
                id INTEGER NOT NULL PRIMARY KEY,
                user_id INTEGER NOT NULL,
                title VARCHAR(150) NOT NULL,
                period VARCHAR(20) NOT NULL,
                target_books INTEGER NOT NULL,
                target_pages INTEGER NOT NULL,
                start_date DATE NOT NULL,
                end_date DATE NOT NULL,
                CONSTRAINT nonnegative_goal_targets CHECK (
                    target_books >= 0 AND target_pages >= 0
                ),
                CONSTRAINT valid_goal_dates
                    CHECK (end_date >= start_date),
                FOREIGN KEY (user_id)
                    REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS reading_sessions (
                id INTEGER NOT NULL PRIMARY KEY,
                user_book_id INTEGER NOT NULL,
                session_date DATE NOT NULL,
                duration_minutes INTEGER NOT NULL,
                pages_read INTEGER NOT NULL,
                comment TEXT,
                CONSTRAINT positive_duration
                    CHECK (duration_minutes > 0),
                CONSTRAINT nonnegative_pages_read
                    CHECK (pages_read >= 0),
                FOREIGN KEY (user_book_id)
                    REFERENCES user_books(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER NOT NULL PRIMARY KEY,
                user_book_id INTEGER NOT NULL,
                note_type VARCHAR(30) NOT NULL,
                content TEXT NOT NULL,
                created_at DATETIME NOT NULL,
                FOREIGN KEY (user_book_id)
                    REFERENCES user_books(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS reviews (
                id INTEGER NOT NULL PRIMARY KEY,
                user_book_id INTEGER NOT NULL UNIQUE,
                rating INTEGER NOT NULL,
                review_text TEXT,
                created_at DATETIME NOT NULL,
                CONSTRAINT valid_rating
                    CHECK (rating >= 1 AND rating <= 5),
                FOREIGN KEY (user_book_id)
                    REFERENCES user_books(id) ON DELETE CASCADE
            );
        """)

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()
