
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import require_organization_role

from app.schemas.module import (
    ModuleCreate,
    ModuleUpdate,
    ModuleResponse,
)

from app.services.module_service import (
    create_module,
    get_course_modules,
    get_module,
    update_module,
    delete_module,
)

from app.services.course_service import get_course
from app.models.course_assignment import CourseAssignment


router = APIRouter(
    prefix="/organizations/{organization_id}/courses/{course_id}/modules",
    tags=["Modules"],
)


def verify_course_access(db, membership, course):
    if membership.role == "company_admin":
        return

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


# 1. Créer un module
@router.post(
    "/",
    response_model=ModuleResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_new_module(
    organization_id: UUID,
    course_id: UUID,
    module_data: ModuleCreate,
    membership=Depends(
        require_organization_role("company_admin")
    ),
    db: Session = Depends(get_db),
):
    course = get_course(db, course_id, organization_id)

    if not course:
        raise HTTPException(
            status_code=404,
            detail="Formation introuvable.",
        )

    return create_module(
        db=db,
        course_id=course.id,
        title=module_data.title,
        description=module_data.description,
        position=module_data.position,
    )


# 2. Lister les modules
@router.get(
    "/",
    response_model=list[ModuleResponse],
)
def list_modules(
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
    course = get_course(db, course_id, organization_id)

    if not course:
        raise HTTPException(
            status_code=404,
            detail="Formation introuvable.",
        )

    verify_course_access(db, membership, course)

    return get_course_modules(db, course.id)


# 3. Consulter un module
@router.get(
    "/{module_id}",
    response_model=ModuleResponse,
)
def retrieve_module(
    organization_id: UUID,
    course_id: UUID,
    module_id: UUID,
    membership=Depends(
        require_organization_role(
            "company_admin",
            "learner",
        )
    ),
    db: Session = Depends(get_db),
):
    course = get_course(db, course_id, organization_id)

    if not course:
        raise HTTPException(
            status_code=404,
            detail="Formation introuvable.",
        )

    verify_course_access(db, membership, course)

    module = get_module(db, module_id, course.id)

    if not module:
        raise HTTPException(
            status_code=404,
            detail="Module introuvable.",
        )

    return module


# 4. Modifier un module
@router.patch(
    "/{module_id}",
    response_model=ModuleResponse,
)
def edit_module(
    organization_id: UUID,
    course_id: UUID,
    module_id: UUID,
    module_data: ModuleUpdate,
    membership=Depends(
        require_organization_role("company_admin")
    ),
    db: Session = Depends(get_db),
):
    course = get_course(db, course_id, organization_id)

    if not course:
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

    return update_module(
        db=db,
        module=module,
        title=module_data.title,
        description=module_data.description,
        position=module_data.position,
    )


# 5. Supprimer un module
@router.delete(
    "/{module_id}",
)
def remove_module(
    organization_id: UUID,
    course_id: UUID,
    module_id: UUID,
    membership=Depends(
        require_organization_role("company_admin")
    ),
    db: Session = Depends(get_db),
):
    course = get_course(db, course_id, organization_id)

    if not course:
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

    delete_module(db, module)

    return {"message": "Module supprimé avec succès."}
