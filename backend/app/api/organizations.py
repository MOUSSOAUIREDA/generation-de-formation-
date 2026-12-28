
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.permissions import require_organization_role
from app.core.database import get_db
from app.core.dependencies import get_current_user

from app.models.user import User

from app.schemas.organization import (
    OrganizationCreate,
    OrganizationResponse,
)
from app.schemas.membership import OrganizationMemberResponse

from app.services.organization_service import create_organization
from app.services.membership_service import get_organization_members


router = APIRouter(
    prefix="/organizations",
    tags=["Entreprises"],
)


# 1. Créer une entreprise
@router.post(
    "/",
    response_model=OrganizationResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_company(
    organization_data: OrganizationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        organization = create_organization(
            db=db,
            user_id=current_user.id,
            name=organization_data.name,
            industry=organization_data.industry,
            description=organization_data.description,
        )

        return {
            "id": str(organization.id),
            "name": organization.name,
            "industry": organization.industry,
            "description": organization.description,
            "company_code": organization.company_code,
        }

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur lors de la création de l'entreprise.",
        )


# 2. Vérifier l'accès à une entreprise
@router.get("/{organization_id}/access")
def check_organization_access(
    organization_id: UUID,
    membership=Depends(
        require_organization_role(
            "company_admin",
            "learner",
        )
    ),
):
    return {
        "message": "Accès autorisé.",
        "organization_id": str(membership.organization_id),
        "role": membership.role,
        "status": membership.status,
    }


# 3. Vérifier l'accès administrateur
@router.get("/{organization_id}/admin-access")
def check_admin_access(
    organization_id: UUID,
    membership=Depends(
        require_organization_role("company_admin")
    ),
):
    return {
        "message": "Accès administrateur autorisé.",
        "role": membership.role,
        "organization_id": str(membership.organization_id),
    }


# 4. Consulter les membres d'une entreprise
@router.get(
    "/{organization_id}/members",
    response_model=list[OrganizationMemberResponse],
)
def list_organization_members(
    organization_id: UUID,
    membership=Depends(
        require_organization_role("company_admin")
    ),
    db: Session = Depends(get_db),
):
    return get_organization_members(
        db=db,
        organization_id=organization_id,
    )
