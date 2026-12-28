
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict


# Réponse possible
class AnswerCreate(BaseModel):
    content: str = Field(min_length=1, max_length=1000)
    is_correct: bool = False
    explanation: str | None = None


class AnswerResponse(BaseModel):
    id: UUID
    question_id: UUID
    content: str
    is_correct: bool
    explanation: str | None = None

    model_config = ConfigDict(from_attributes=True)


# Question
class QuestionCreate(BaseModel):
    content: str = Field(min_length=3)
    question_type: str = "qcm"
    points: int = Field(default=1, ge=1)
    position: int = Field(default=1, ge=1)
    answers: list[AnswerCreate] = Field(min_length=2)


class QuestionResponse(BaseModel):
    id: UUID
    quiz_id: UUID
    content: str
    question_type: str
    points: int
    position: int
    answers: list[AnswerResponse] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


# Quiz
class QuizCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: str | None = None
    passing_score: int = Field(default=70, ge=0, le=100)
    questions: list[QuestionCreate] = Field(min_length=1)


class QuizResponse(BaseModel):
    id: UUID
    lesson_id: UUID
    title: str
    description: str | None
    passing_score: int
    created_at: datetime
    questions: list[QuestionResponse] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)
