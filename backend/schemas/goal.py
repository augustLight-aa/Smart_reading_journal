
from datetime import date

from pydantic import BaseModel, ConfigDict, Field, model_validator


class GoalCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(
        default="My reading goal",
        min_length=1,
        max_length=150
    )
    period: str = Field(
        default="monthly",
        min_length=1,
        max_length=20
    )
    target_books: int = Field(default=0, ge=0)
    target_pages: int = Field(default=0, ge=0)
    start_date: date
    end_date: date

    @model_validator(mode="after")
    def check_dates_and_targets(self):
        if self.end_date < self.start_date:
            raise ValueError(
                "End date cannot be earlier than start date"
            )

        if self.target_books == 0 and self.target_pages == 0:
            raise ValueError(
                "Set at least one reading target"
            )

        return self


class GoalResponse(BaseModel):
    id: int
    title: str
    period: str
    target_books: int
    target_pages: int
    start_date: date
    end_date: date

    model_config = ConfigDict(from_attributes=True)


class GoalProgressResponse(GoalResponse):
    completed_books: int
    pages_read: int
    books_progress: float
    pages_progress: float
