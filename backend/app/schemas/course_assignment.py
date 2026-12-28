from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class CourseAssignmentCreate(BaseModel):
    membership_id: UUID


class CourseAssignmentResponse(BaseModel):
    id: UUID
    course_id: UUID
    membership_id: UUID
    status: str
    assigned_at: datetime

    model_config = ConfigDict(from_attributes=True)
