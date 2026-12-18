
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ReviewCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    rating: int = Field(ge=1, le=5)
    review_text: str | None = Field(
        default=None,
        max_length=10000
    )


class ReviewUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    rating: int | None = Field(default=None, ge=1, le=5)
    review_text: str | None = Field(
        default=None,
        max_length=10000
    )


class ReviewResponse(BaseModel):
    id: int
    user_book_id: int
    rating: int
    review_text: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
