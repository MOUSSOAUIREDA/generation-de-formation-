
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict


class CourseCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: str | None = None


class CourseUpdate(BaseModel):
    title: str | None = Field(
        default=None,
        min_length=3,
        max_length=200,
    )
    description: str | None = None


class CourseResponse(BaseModel):
    id: UUID
    organization_id: UUID
    title: str
    description: str | None
    status: str
    source_document_id: UUID | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
