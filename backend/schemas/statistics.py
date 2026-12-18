
from pydantic import BaseModel


class GenreStatistic(BaseModel):
    genre: str
    books_count: int


class MonthlyStatistic(BaseModel):
    month: str
    pages_read: int
    reading_minutes: int


class ReadingStatistics(BaseModel):
    total_books: int
    completed_books: int
    currently_reading: int
    want_to_read: int
    paused: int
    total_pages_read: int
    total_reading_minutes: int
    average_rating: float | None
    genres: list[GenreStatistic]
    monthly_activity: list[MonthlyStatistic]
