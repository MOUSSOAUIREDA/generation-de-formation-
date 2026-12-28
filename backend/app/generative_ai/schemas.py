from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class CourseGenerationRequest(BaseModel):
    topic: str = Field(min_length=3, max_length=200)
    level: str = Field(min_length=2, max_length=50)
    objectives: str = Field(min_length=10, max_length=2000)
    source_document_id: UUID | None = None
    generate_quizzes: bool = False
    questions_per_quiz: int = Field(default=5, ge=1, le=20)
    generate_visuals: bool = True


class LessonPlan(BaseModel):
    title: str = Field(min_length=3, max_length=200)


class ModulePlan(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=10)
    lessons: list[LessonPlan] = Field(min_length=3, max_length=3)


class CoursePlan(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(min_length=3, max_length=200)
    level: str
    objectives: str
    modules: list[ModulePlan] = Field(min_length=4, max_length=4)


class DocumentResponse(BaseModel):
    id: UUID
    organization_id: UUID
    uploaded_by_user_id: UUID | None = None
    filename: str
    file_type: str
    file_size: int
    char_count: int
    chunk_count: int
    status: str
    error_message: str | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DocumentDetailResponse(DocumentResponse):
    preview: str = ""


class DocumentAskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=2000)
    top_k: int = Field(default=5, ge=1, le=12)


class DocumentChunkSource(BaseModel):
    chunk_index: int
    score: float
    excerpt: str


class DocumentAskResponse(BaseModel):
    document_id: UUID
    filename: str
    question: str
    answer: str
    sources: list[DocumentChunkSource]
