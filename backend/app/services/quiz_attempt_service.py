
from uuid import UUID

from sqlalchemy.orm import Session, joinedload

from app.models.quiz import Quiz
from app.models.question import Question
from app.models.quiz_attempt import QuizAttempt
from app.models.user import User
from app.models.quiz_attempt_answer import QuizAttemptAnswer

from app.schemas.quiz_attempt import QuizSubmission


def submit_quiz(
    db: Session,
    quiz_id: UUID,
    user_id: UUID,
    submission: QuizSubmission,
):
    quiz = (
        db.query(Quiz)
        .options(
            joinedload(Quiz.questions).joinedload(Question.answers)
        )
        .filter(Quiz.id == quiz_id)
        .first()
    )

    if not quiz:
        raise ValueError("Quiz introuvable.")

    questions = quiz.questions

    if not questions:
        raise ValueError("Ce quiz ne contient aucune question.")

    question_by_id = {question.id: question for question in questions}
    submitted_by_id = {}

    for submitted in submission.answers:
        if submitted.question_id not in question_by_id:
            raise ValueError(
                "Une question soumise ne correspond pas à ce quiz."
            )

        if submitted.question_id in submitted_by_id:
            raise ValueError(
                "Une même question ne peut pas être soumise plusieurs fois."
            )

        if len(submitted.selected_answer_ids) != len(
            set(submitted.selected_answer_ids)
        ):
            raise ValueError("Une réponse a été sélectionnée plusieurs fois.")

        submitted_by_id[submitted.question_id] = submitted.selected_answer_ids

    total_points = sum(question.points for question in questions)

    if total_points <= 0:
        raise ValueError("Le total des points du quiz est invalide.")

    earned_points = 0
    corrections = []

    try:
        attempt = QuizAttempt(
            user_id=user_id,
            quiz_id=quiz.id,
            score=0,
            earned_points=0,
            total_points=total_points,
            passed=False,
        )

        db.add(attempt)
        db.flush()

        for question in questions:
            selected_ids = submitted_by_id.get(question.id, [])

            valid_answer_ids = {
                answer.id for answer in question.answers
            }

            if not set(selected_ids).issubset(valid_answer_ids):
                raise ValueError(
                    "Une réponse sélectionnée ne correspond pas à cette question."
                )

            correct_ids = {
                answer.id
                for answer in question.answers
                if answer.is_correct
            }

            if not correct_ids:
                raise ValueError(
                    f"La question '{question.content}' ne possède aucune bonne réponse."
                )

            if (
                question.question_type == "single_choice"
                and len(correct_ids) != 1
            ):
                raise ValueError("Question single_choice mal configurée.")

            if (
                question.question_type == "multiple_choice"
                and len(correct_ids) < 2
            ):
                raise ValueError("Question multiple_choice mal configurée.")

            if (
                question.question_type == "true_false"
                and len(question.answers) != 2
            ):
                raise ValueError("Question true_false mal configurée.")

            # Pour une question à choix multiples,
            # toutes les bonnes réponses doivent être sélectionnées,
            # sans sélectionner de mauvaise réponse.
            is_correct = set(selected_ids) == correct_ids

            points_earned = question.points if is_correct else 0
            earned_points += points_earned

            db.add(
                QuizAttemptAnswer(
                    attempt_id=attempt.id,
                    question_id=question.id,
                    selected_answer_ids=[
                        str(answer_id) for answer_id in selected_ids
                    ],
                    is_correct=is_correct,
                    points_earned=points_earned,
                )
            )

            corrections.append(
                {
                    "question_id": question.id,
                    "question_content": question.content,
                    "selected_answer_ids": selected_ids,
                    "correct_answer_ids": sorted(
                        correct_ids, key=str
                    ),
                    "is_correct": is_correct,
                    "points_earned": points_earned,
                    "points_possible": question.points,
                    "answers": [
                        {
                            "id": answer.id,
                            "content": answer.content,
                            "is_correct": answer.is_correct,
                            "explanation": answer.explanation,
                        }
                        for answer in question.answers
                    ],
                }
            )

        score = round((earned_points / total_points) * 100)
        passed = score >= quiz.passing_score

        attempt.score = score
        attempt.earned_points = earned_points
        attempt.total_points = total_points
        attempt.passed = passed

        db.commit()
        db.refresh(attempt)

        return {
            "attempt_id": attempt.id,
            "quiz_id": quiz.id,
            "score": score,
            "earned_points": earned_points,
            "total_points": total_points,
            "passed": passed,
            "passing_score": quiz.passing_score,
            "completed_at": attempt.completed_at,
            "corrections": corrections,
        }

    except Exception:
        db.rollback()
        raise


def get_user_quiz_attempts(
    db: Session,
    quiz_id: UUID,
    user_id: UUID,
):
    return (
        db.query(QuizAttempt)
        .filter(
            QuizAttempt.quiz_id == quiz_id,
            QuizAttempt.user_id == user_id,
        )
        .order_by(QuizAttempt.completed_at.desc())
        .all()
    )

def get_organization_quiz_attempts(
    db: Session,
    quiz_id: UUID,
    organization_id: UUID,
):
    from app.models.membership import Membership
    from app.models.course import Course
    from app.models.module import Module
    from app.models.lesson import Lesson

    results = (
        db.query(QuizAttempt, User, Quiz, Course)
        .join(User, User.id == QuizAttempt.user_id)
        .join(Quiz, Quiz.id == QuizAttempt.quiz_id)
        .join(Lesson, Lesson.id == Quiz.lesson_id)
        .join(Module, Module.id == Lesson.module_id)
        .join(Course, Course.id == Module.course_id)
        .join(Membership, Membership.user_id == QuizAttempt.user_id)
        .filter(
            QuizAttempt.quiz_id == quiz_id,
            Course.organization_id == organization_id,
            Membership.organization_id == organization_id,
            Membership.role == "learner",
            Membership.status.in_(["active", "suspended"]),
        )
        .order_by(QuizAttempt.completed_at.desc())
        .all()
    )

    return results
