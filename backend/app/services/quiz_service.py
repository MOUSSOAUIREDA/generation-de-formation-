from sqlalchemy.orm import Session, joinedload

from app.models.answer import Answer
from app.models.question import Question
from app.models.quiz import Quiz


def create_quiz(db: Session, lesson_id, quiz_data):
    quiz = Quiz(
        lesson_id=lesson_id,
        title=quiz_data.title,
        description=quiz_data.description,
        passing_score=quiz_data.passing_score,
    )

    try:
        db.add(quiz)
        db.flush()

        for question_data in quiz_data.questions:
            question = Question(
                quiz_id=quiz.id,
                content=question_data.content,
                question_type=question_data.question_type,
                points=question_data.points,
                position=question_data.position,
            )

            db.add(question)
            db.flush()

            for answer_data in question_data.answers:
                answer = Answer(
                    question_id=question.id,
                    content=answer_data.content,
                    is_correct=answer_data.is_correct,
                    explanation=answer_data.explanation,
                )

                db.add(answer)

        db.commit()
        db.refresh(quiz)

    except Exception:
        db.rollback()
        raise

    return get_quiz(db, quiz.id)


def get_quiz(db: Session, quiz_id):
    return (
        db.query(Quiz)
        .options(
            joinedload(Quiz.questions)
            .joinedload(Question.answers)
        )
        .filter(Quiz.id == quiz_id)
        .first()
    )


def get_lesson_quizzes(db: Session, lesson_id):
    return (
        db.query(Quiz)
        .options(
            joinedload(Quiz.questions)
            .joinedload(Question.answers)
        )
        .filter(Quiz.lesson_id == lesson_id)
        .order_by(Quiz.created_at.desc())
        .all()
    )
