from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict


class LessonCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    content: str | None = None
    position: int = Field(default=1, ge=1)


class LessonUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=200)
    content: str | None = None
    position: int | None = Field(default=None, ge=1)


class LessonResponse(BaseModel):
    id: UUID
    module_id: UUID
    title: str
    content: str | None
    visual_svg: str | None = None
    position: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)