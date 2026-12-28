
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from uuid import UUID

from app.core.database import get_db
from app.core.dependencies import get_current_user

from app.models.user import User
from app.models.membership import Membership
from app.models.organization import Organization

from app.schemas.membership import (
    JoinOrganizationRequest,
    JoinRequestResponse,
    PendingRequestResponse,
)

from app.services.membership_service import (
    request_to_join,
    get_pending_requests,
    approve_membership,
    reject_membership,
    get_organization_members,
)


router = APIRouter(
    prefix="/memberships",
    tags=["Adhésions"],
)


# ==========================================
# 1. RÉCUPÉRER MES ENTREPRISES
# ==========================================

@router.get("/mine")
def get_my_organizations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    memberships = (
        db.query(Membership, Organization)
        .join(
            Organization,
            Membership.organization_id == Organization.id
        )
        .filter(
            Membership.user_id == current_user.id,
            Membership.status == "active",
        )
        .all()
    )

    return [
        {
            "id": str(organization.id),
            "name": organization.name,
            "role": membership.role,
            "status": membership.status,
        }
        for membership, organization in memberships
    ]


# ==========================================
# 2. REJOINDRE UNE ENTREPRISE
# ==========================================

@router.post(
    "/join",
    response_model=JoinRequestResponse,
    status_code=status.HTTP_201_CREATED,
)
def join_organization(
    request_data: JoinOrganizationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        membership, organization = request_to_join(
            db=db,
            user_id=current_user.id,
            company_code=request_data.company_code,
        )

        return {
            "message": "Demande envoyée avec succès.",
            "organization_name": organization.name,
            "status": membership.status,
        }

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        )

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur lors de l'envoi de la demande.",
        )


# ==========================================
# 3. CONSULTER LES DEMANDES EN ATTENTE
# ==========================================

@router.get(
    "/requests",
    response_model=list[PendingRequestResponse],
)
def list_pending_requests(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    admin_memberships = db.query(Membership).filter(
        Membership.user_id == current_user.id,
        Membership.role == "company_admin",
        Membership.status == "active",
    ).all()

    if not admin_memberships:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Accès réservé aux administrateurs d'entreprise.",
        )

    results = []

    for admin_membership in admin_memberships:
        requests = get_pending_requests(
            db=db,
            organization_id=admin_membership.organization_id,
        )

        for membership, user in requests:
            results.append({
                "membership_id": str(membership.id),
                "user_id": str(user.id),
                "first_name": user.first_name,
                "last_name": user.last_name,
                "email": user.email,
                "role": membership.role,
                "status": membership.status,
            })

    return results


# ==========================================
# 4. ACCEPTER UNE DEMANDE
# ==========================================

@router.patch("/{membership_id}/approve")
def approve_membership_request(
    membership_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    admin_memberships = db.query(Membership).filter(
        Membership.user_id == current_user.id,
        Membership.role == "company_admin",
        Membership.status == "active",
    ).all()

    if not admin_memberships:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Accès réservé aux administrateurs d'entreprise.",
        )

    for admin_membership in admin_memberships:
        try:
            membership = approve_membership(
                db=db,
                membership_id=membership_id,
                organization_id=admin_membership.organization_id,
            )

            return {
                "message": "Demande acceptée avec succès.",
                "membership_id": str(membership.id),
                "status": membership.status,
            }

        except ValueError:
            continue

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Demande introuvable ou accès non autorisé.",
    )


# ==========================================
# 5. REFUSER UNE DEMANDE
# ==========================================

@router.patch("/{membership_id}/reject")
def reject_membership_request(
    membership_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    admin_memberships = db.query(Membership).filter(
        Membership.user_id == current_user.id,
        Membership.role == "company_admin",
        Membership.status == "active",
    ).all()

    if not admin_memberships:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Accès réservé aux administrateurs d'entreprise.",
        )

    for admin_membership in admin_memberships:
        try:
            membership = reject_membership(
                db=db,
                membership_id=membership_id,
                organization_id=admin_membership.organization_id,
            )

            return {
                "message": "Demande refusée avec succès.",
                "membership_id": str(membership.id),
                "status": membership.status,
            }

        except ValueError:
            continue

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Demande introuvable ou accès non autorisé.",
    )



# ==========================================
# 6. CONSULTER LES EMPLOYÉS DE L'ENTREPRISE
# ==========================================

@router.get("/members")
def list_organization_members(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    admin_memberships = db.query(Membership).filter(
        Membership.user_id == current_user.id,
        Membership.role == "company_admin",
        Membership.status == "active",
    ).all()

    if not admin_memberships:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Accès réservé aux directeurs d'entreprise.",
        )

    results = []

    for admin_membership in admin_memberships:
        members = get_organization_members(
            db=db,
            organization_id=admin_membership.organization_id,
        )

        results.append({
            "organization_id": str(admin_membership.organization_id),
            "members": members,
        })

    return results
