
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.permissions import require_organization_role
from app.models.user import User
from app.models.course_assignment import CourseAssignment

from app.schemas.lesson import (
    LessonCreate,
    LessonUpdate,
    LessonResponse,
)

from app.services.lesson_service import (
    create_lesson,
    get_module_lessons,
    get_lesson,
    update_lesson,
    delete_lesson,
)

from app.services.module_service import get_module
from app.services.course_service import get_course


router = APIRouter(
    prefix="/organizations",
    tags=["Leçons"],
)


def verify_module_access(
    db,
    organization_id,
    course_id,
    module_id,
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

    return module


# 1. Créer une leçon
@router.post(
    "/{organization_id}/courses/{course_id}/modules/{module_id}/lessons/",
    response_model=LessonResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_lesson_route(
    organization_id: UUID,
    course_id: UUID,
    module_id: UUID,
    data: LessonCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    membership=Depends(
        require_organization_role("company_admin")
    ),
):
    verify_module_access(db, organization_id, course_id, module_id, membership)

    return create_lesson(db, module_id, data)


# 2. Consulter les leçons d'un module
@router.get(
    "/{organization_id}/courses/{course_id}/modules/{module_id}/lessons/",
    response_model=list[LessonResponse],
)
def list_lessons_route(
    organization_id: UUID,
    course_id: UUID,
    module_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    membership=Depends(
        require_organization_role(
            "company_admin",
            "learner",
        )
    ),
):
    verify_module_access(db, organization_id, course_id, module_id, membership)

    return get_module_lessons(db, module_id)


# 3. Consulter une leçon
@router.get(
    "/{organization_id}/courses/{course_id}/modules/{module_id}/lessons/{lesson_id}",
    response_model=LessonResponse,
)
def get_lesson_route(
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
    verify_module_access(db, organization_id, course_id, module_id, membership)

    lesson = get_lesson(db, lesson_id, module_id)

    if not lesson:
        raise HTTPException(
            status_code=404,
            detail="Leçon introuvable."
        )

    return lesson


# 4. Modifier une leçon
@router.patch(
    "/{organization_id}/courses/{course_id}/modules/{module_id}/lessons/{lesson_id}",
    response_model=LessonResponse,
)
def update_lesson_route(
    organization_id: UUID,
    course_id: UUID,
    module_id: UUID,
    lesson_id: UUID,
    data: LessonUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    membership=Depends(
        require_organization_role("company_admin")
    ),
):
    verify_module_access(db, organization_id, course_id, module_id, membership)

    lesson = get_lesson(db, lesson_id, module_id)

    if not lesson:
        raise HTTPException(
            status_code=404,
            detail="Leçon introuvable."
        )

    return update_lesson(db, lesson, data)


# 5. Supprimer une leçon
@router.delete(
    "/{organization_id}/courses/{course_id}/modules/{module_id}/lessons/{lesson_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_lesson_route(
    organization_id: UUID,
    course_id: UUID,
    module_id: UUID,
    lesson_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    membership=Depends(
        require_organization_role("company_admin")
    ),
):
    verify_module_access(db, organization_id, course_id, module_id, membership)

    lesson = get_lesson(db, lesson_id, module_id)

    if not lesson:
        raise HTTPException(
            status_code=404,
            detail="Leçon introuvable."
        )

    delete_lesson(db, lesson)
