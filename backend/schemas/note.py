
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

NoteType = Literal["thought", "quote"]


class NoteCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    note_type: NoteType = "thought"
    content: str = Field(
        min_length=1,
        max_length=10000
    )


class NoteResponse(BaseModel):
    id: int
    user_book_id: int
    note_type: NoteType
    content: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
