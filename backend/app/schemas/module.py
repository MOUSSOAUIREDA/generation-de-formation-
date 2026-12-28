from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict


class ModuleCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: str | None = None
    position: int = Field(default=1, ge=1)


class ModuleUpdate(BaseModel):
    title: str | None = Field(
        default=None,
        min_length=3,
        max_length=200,
    )
    description: str | None = None
    position: int | None = Field(default=None, ge=1)


class ModuleResponse(BaseModel):
    id: UUID
    course_id: UUID
    title: str
    description: str | None
    position: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
