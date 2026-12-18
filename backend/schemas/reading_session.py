
from datetime import date

from pydantic import BaseModel, ConfigDict, Field


class ReadingSessionCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    session_date: date = Field(default_factory=date.today)
    duration_minutes: int = Field(gt=0)
    pages_read: int = Field(default=0, ge=0)
    comment: str | None = Field(default=None, max_length=2000)


class ReadingSessionUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    session_date: date | None = None
    duration_minutes: int | None = Field(default=None, gt=0)
    pages_read: int | None = Field(default=None, ge=0)
    comment: str | None = Field(default=None, max_length=2000)


class ReadingSessionResponse(BaseModel):
    id: int
    user_book_id: int
    session_date: date
    duration_minutes: int
    pages_read: int
    comment: str | None

    model_config = ConfigDict(from_attributes=True)
