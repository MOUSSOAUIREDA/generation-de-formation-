import uuid

from sqlalchemy import (
    Column,
    Integer,
    Boolean,
    ForeignKey,
    JSON,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.database import Base


class QuizAttemptAnswer(Base):
    __tablename__ = "quiz_attempt_answers"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    attempt_id = Column(
        UUID(as_uuid=True),
        ForeignKey("quiz_attempts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    question_id = Column(
        UUID(as_uuid=True),
        ForeignKey("questions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    selected_answer_ids = Column(
        JSON,
        nullable=False,
        default=list,
    )

    is_correct = Column(Boolean, nullable=False, default=False)

    points_earned = Column(Integer, nullable=False, default=0)

    attempt = relationship(
        "QuizAttempt",
        back_populates="answers",
    )

    question = relationship("Question")
