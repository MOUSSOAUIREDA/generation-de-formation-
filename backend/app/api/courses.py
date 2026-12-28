
import logging
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import require_organization_role
from app.models.course_assignment import CourseAssignment

from app.schemas.course import (
    CourseCreate,
    CourseUpdate,
    CourseResponse,
)

from app.schemas.course_assignment import (
    CourseAssignmentCreate,
    CourseAssignmentResponse,
)

from app.services.course_assignment_service import (
    assign_course_to_employee,
    get_course_assignments,
)

from app.services.course_service import (
    create_course,
    get_organization_courses,
    get_employee_courses,
    get_course,
    update_course,
    delete_course,
)


logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/organizations/{organization_id}/courses",
    tags=["Formations"],
)


# 2. Créer une formation manuellement
@router.post(
    "/",
    response_model=CourseResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_new_course(
    organization_id: UUID,
    course_data: CourseCreate,
    membership=Depends(
        require_organization_role("company_admin")
    ),
    db: Session = Depends(get_db),
):
    return create_course(
        db=db,
        organization_id=organization_id,
        title=course_data.title,
        description=course_data.description,
    )


# 3. Lister les formations
@router.get(
    "/",
    response_model=list[CourseResponse],
)
def list_courses(
    organization_id: UUID,
    membership=Depends(
        require_organization_role(
            "company_admin",
            "learner",
        )
    ),
    db: Session = Depends(get_db),
):
    if membership.role == "company_admin":
        return get_organization_courses(
            db=db,
            organization_id=organization_id,
        )

    return get_employee_courses(
        db=db,
        organization_id=organization_id,
        membership_id=membership.id,
    )

# 4. Consulter une formation
@router.get(
    "/{course_id}",
    response_model=CourseResponse,
)
def retrieve_course(
    organization_id: UUID,
    course_id: UUID,
    membership=Depends(
        require_organization_role(
            "company_admin",
            "learner",
        )
    ),
    db: Session = Depends(get_db),
):
    course = get_course(
        db,
        course_id,
        organization_id,
    )

    if not course:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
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
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Formation introuvable.",
            )

    return course


# 5. Modifier une formation
@router.patch(
    "/{course_id}",
    response_model=CourseResponse,
)
def edit_course(
    organization_id: UUID,
    course_id: UUID,
    course_data: CourseUpdate,
    membership=Depends(
        require_organization_role("company_admin")
    ),
    db: Session = Depends(get_db),
):
    course = get_course(
        db,
        course_id,
        organization_id,
    )

    if not course:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Formation introuvable.",
        )

    return update_course(
        db=db,
        course=course,
        title=course_data.title,
        description=course_data.description,
    )


# 6. Supprimer une formation
@router.delete(
    "/{course_id}",
)
def remove_course(
    organization_id: UUID,
    course_id: UUID,
    membership=Depends(
        require_organization_role("company_admin")
    ),
    db: Session = Depends(get_db),
):
    course = get_course(
        db,
        course_id,
        organization_id,
    )

    if not course:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Formation introuvable.",
        )

    delete_course(db, course)

    return {
        "message": "Formation supprimée avec succès."
    }

# 7. Affecter une formation à un employé
@router.post(
    "/{course_id}/assignments",
    response_model=CourseAssignmentResponse,
    status_code=status.HTTP_201_CREATED,
)
def assign_course(
    organization_id: UUID,
    course_id: UUID,
    assignment_data: CourseAssignmentCreate,
    membership=Depends(
        require_organization_role("company_admin")
    ),
    db: Session = Depends(get_db),
):
    try:
        return assign_course_to_employee(
            db=db,
            organization_id=organization_id,
            course_id=course_id,
            membership_id=assignment_data.membership_id,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


# ==========================================
# 8. CONSULTER LES AFFECTATIONS D'UNE FORMATION
# ==========================================

@router.get(
    "/{course_id}/assignments",
    response_model=list[CourseAssignmentResponse],
)
def list_course_assignments(
    organization_id: UUID,
    course_id: UUID,
    membership=Depends(
        require_organization_role("company_admin")
    ),
    db: Session = Depends(get_db),
):
    course = get_course(
        db=db,
        course_id=course_id,
        organization_id=organization_id,
    )

    if not course:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Formation introuvable.",
        )

    return get_course_assignments(
        db=db,
        course_id=course_id,
    )
