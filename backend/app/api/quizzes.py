from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.permissions import require_organization_role

from app.models.user import User
from app.models.course_assignment import CourseAssignment

from app.schemas.quiz import QuizCreate, QuizResponse
from app.schemas.quiz_attempt import (
    LearnerQuizResponse,
    QuizSubmission,
    QuizAttemptResponse,
)

from app.services.quiz_service import (
    create_quiz,
    get_quiz,
    get_lesson_quizzes,
)

from app.services.quiz_attempt_service import (
    submit_quiz,
    get_user_quiz_attempts,
    get_organization_quiz_attempts,
)

from app.services.lesson_service import get_lesson
from app.services.module_service import get_module
from app.services.course_service import get_course


router = APIRouter(
    prefix="/organizations",
    tags=["Quiz"],
)


# ==========================================
# VERIFIER L'ACCES A UNE LEÇON
# ==========================================

def verify_lesson_access(
    db,
    organization_id,
    course_id,
    module_id,
    lesson_id,
    membership,
):
    course = get_course(db, course_id, organization_id)

    if not course:
        raise HTTPException(
            status_code=404,
            detail="Formation introuvable.",
        )

    if membership.role == "learner":
        assignment = db.query(CourseAssignment).filter(
            CourseAssignment.course_id == course.id,
            CourseAssignment.membership_id == membership.id,
            CourseAssignment.status == "assigned",
        ).first()

        if not assignment:
            raise HTTPException(
                status_code=404,
                detail="Formation introuvable.",
            )

    module = get_module(db, module_id, course.id)

    if not module:
        raise HTTPException(
            status_code=404,
            detail="Module introuvable.",
        )

    lesson = get_lesson(db, lesson_id, module.id)

    if not lesson:
        raise HTTPException(
            status_code=404,
            detail="Leçon introuvable.",
        )

    return lesson


# ==========================================
# CREER UN QUIZ MANUELLEMENT
# ==========================================

@router.post(
    "/{organization_id}/courses/{course_id}/modules/{module_id}/lessons/{lesson_id}/quizzes/",
    response_model=QuizResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_quiz_route(
    organization_id: UUID,
    course_id: UUID,
    module_id: UUID,
    lesson_id: UUID,
    data: QuizCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    membership=Depends(
        require_organization_role("company_admin")
    ),
):
    verify_lesson_access(
        db,
        organization_id,
        course_id,
        module_id,
        lesson_id,
        membership,
    )

    return create_quiz(db, lesson_id, data)


# ==========================================
# LISTER LES QUIZ SANS AFFICHER LES CORRECTIONS
# ==========================================

@router.get(
    "/{organization_id}/courses/{course_id}/modules/{module_id}/lessons/{lesson_id}/quizzes/",
    response_model=list[LearnerQuizResponse],
)
def list_quizzes_route(
    organization_id: UUID,
    course_id: UUID,
    module_id: UUID,
    lesson_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    membership=Depends(
        require_organization_role(
            "company_admin",
            "learner",
        )
    ),
):
    verify_lesson_access(
        db,
        organization_id,
        course_id,
        module_id,
        lesson_id,
        membership,
    )

    return get_lesson_quizzes(db, lesson_id)


# ==========================================
# CONSULTER UN QUIZ SANS AFFICHER LES CORRECTIONS
# ==========================================

@router.get(
    "/{organization_id}/courses/{course_id}/modules/{module_id}/lessons/{lesson_id}/quizzes/{quiz_id}",
    response_model=LearnerQuizResponse,
)
def get_quiz_route(
    organization_id: UUID,
    course_id: UUID,
    module_id: UUID,
    lesson_id: UUID,
    quiz_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    membership=Depends(
        require_organization_role(
            "company_admin",
            "learner",
        )
    ),
):
    verify_lesson_access(
        db,
        organization_id,
        course_id,
        module_id,
        lesson_id,
        membership,
    )

    quiz = get_quiz(db, quiz_id)

    if not quiz or quiz.lesson_id != lesson_id:
        raise HTTPException(
            status_code=404,
            detail="Quiz introuvable.",
        )

    return quiz


# ==========================================
# SOUMETTRE LES REPONSES ET CORRIGER LE QUIZ
# ==========================================

@router.post(
    "/{organization_id}/courses/{course_id}/modules/{module_id}/lessons/{lesson_id}/quizzes/{quiz_id}/submit",
    response_model=QuizAttemptResponse,
)
def submit_quiz_route(
    organization_id: UUID,
    course_id: UUID,
    module_id: UUID,
    lesson_id: UUID,
    quiz_id: UUID,
    submission: QuizSubmission,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    membership=Depends(
        require_organization_role(
            "company_admin",
            "learner",
        )
    ),
):
    verify_lesson_access(
        db,
        organization_id,
        course_id,
        module_id,
        lesson_id,
        membership,
    )

    quiz = get_quiz(db, quiz_id)

    if not quiz or quiz.lesson_id != lesson_id:
        raise HTTPException(
            status_code=404,
            detail="Quiz introuvable.",
        )

    try:
        return submit_quiz(
            db=db,
            quiz_id=quiz_id,
            user_id=current_user.id,
            submission=submission,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )

    except Exception as exc:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Erreur lors de la correction du quiz.",
        ) from exc


# ==========================================
# HISTORIQUE DES TENTATIVES
# ==========================================

@router.get(
    "/{organization_id}/courses/{course_id}/modules/{module_id}/lessons/{lesson_id}/quizzes/{quiz_id}/attempts",
)
def get_quiz_attempts_route(
    organization_id: UUID,
    course_id: UUID,
    module_id: UUID,
    lesson_id: UUID,
    quiz_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    membership=Depends(
        require_organization_role(
            "company_admin",
            "learner",
        )
    ),
):
    verify_lesson_access(
        db,
        organization_id,
        course_id,
        module_id,
        lesson_id,
        membership,
    )

    quiz = get_quiz(db, quiz_id)

    if not quiz or quiz.lesson_id != lesson_id:
        raise HTTPException(
            status_code=404,
            detail="Quiz introuvable.",
        )

    if membership.role == "company_admin":
        results = get_organization_quiz_attempts(
            db=db,
            quiz_id=quiz_id,
            organization_id=organization_id,
        )

        return [
            {
                "attempt_id": str(attempt.id),
                "employee_first_name": user.first_name,
                "employee_last_name": user.last_name,
                "employee_email": user.email,
                "course_title": course.title,
                "quiz_title": quiz_obj.title,
                "score": attempt.score,
                "earned_points": attempt.earned_points,
                "total_points": attempt.total_points,
                "passed": attempt.passed,
                "completed_at": attempt.completed_at,
            }
            for attempt, user, quiz_obj, course in results
        ]

    attempts = get_user_quiz_attempts(
        db=db,
        quiz_id=quiz_id,
        user_id=current_user.id,
    )

    return [
        {
            "attempt_id": str(attempt.id),
            "score": attempt.score,
            "earned_points": attempt.earned_points,
            "total_points": attempt.total_points,
            "passed": attempt.passed,
            "completed_at": attempt.completed_at,
        }
        for attempt in attempts
    ]
