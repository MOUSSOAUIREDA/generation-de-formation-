from sqlalchemy.orm import Session

from app.generative_ai.quiz_generator import (
    generate_quiz_content,
    validate_quiz_data,
)
from app.models.lesson import Lesson
from app.models.quiz import Quiz
from app.schemas.quiz import QuizCreate
from app.services.quiz_service import create_quiz, get_quiz


def generate_and_save_quiz(
    db: Session,
    lesson_id,
    number_of_questions: int = 5,
    rag_context: str | None = None,
):
    """
    Génère un quiz à partir du contenu d'une leçon (et du RAG si disponible),
    valide les données et enregistre le résultat.
    """
    lesson = db.query(Lesson).filter(Lesson.id == lesson_id).first()
    if not lesson:
        raise ValueError("Leçon introuvable.")

    existing_quiz = (
        db.query(Quiz)
        .filter(Quiz.lesson_id == lesson_id)
        .order_by(Quiz.created_at.desc())
        .first()
    )
    if existing_quiz:
        return get_quiz(db, existing_quiz.id)

    if not lesson.content or not lesson.content.strip():
        raise ValueError("Cette leçon ne possède pas encore de contenu.")

    quiz_data = generate_quiz_content(
        lesson_title=lesson.title,
        lesson_content=lesson.content,
        number_of_questions=number_of_questions,
        rag_context=rag_context,
    )

    quiz_data = validate_quiz_data(quiz_data, number_of_questions)
    validated_quiz = QuizCreate.model_validate(quiz_data)

    return create_quiz(
        db=db,
        lesson_id=lesson_id,
        quiz_data=validated_quiz,
    )
