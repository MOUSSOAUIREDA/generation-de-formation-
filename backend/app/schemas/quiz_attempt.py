from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict


# Réponses envoyées par l'apprenant
class SubmittedAnswer(BaseModel):
    question_id: UUID
    selected_answer_ids: list[UUID] = Field(default_factory=list)


class QuizSubmission(BaseModel):
    answers: list[SubmittedAnswer]


# Quiz visible avant soumission : aucune bonne réponse exposée
class LearnerAnswerResponse(BaseModel):
    id: UUID
    content: str

    model_config = ConfigDict(from_attributes=True)


class LearnerQuestionResponse(BaseModel):
    id: UUID
    quiz_id: UUID
    content: str
    question_type: str
    points: int
    position: int
    answers: list[LearnerAnswerResponse] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


class LearnerQuizResponse(BaseModel):
    id: UUID
    lesson_id: UUID
    title: str
    description: str | None
    passing_score: int
    created_at: datetime
    questions: list[LearnerQuestionResponse] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


# Correction affichée après soumission
class CorrectedAnswerResponse(BaseModel):
    id: UUID
    content: str
    is_correct: bool
    explanation: str | None = None

    model_config = ConfigDict(from_attributes=True)


class CorrectedQuestionResponse(BaseModel):
    question_id: UUID
    question_content: str
    selected_answer_ids: list[UUID] = Field(default_factory=list)
    correct_answer_ids: list[UUID] = Field(default_factory=list)
    is_correct: bool
    points_earned: int
    points_possible: int
    answers: list[CorrectedAnswerResponse] = Field(default_factory=list)


class QuizAttemptResponse(BaseModel):
    attempt_id: UUID
    quiz_id: UUID
    score: int
    earned_points: int
    total_points: int
    passed: bool
    passing_score: int
    completed_at: datetime
    corrections: list[CorrectedQuestionResponse] = Field(default_factory=list)
