
from sqlalchemy.orm import Session

from app.models.organization import Organization
from app.models.membership import Membership
from app.models.user import User


def request_to_join(
    db: Session,
    user_id,
    company_code: str,
):
    organization = db.query(Organization).filter(
        Organization.company_code == company_code.upper()
    ).first()

    if not organization:
        raise ValueError("Code entreprise introuvable.")

    existing_membership = db.query(Membership).filter(
        Membership.user_id == user_id,
        Membership.organization_id == organization.id,
    ).first()

    if existing_membership:
        if existing_membership.status == "active":
            raise ValueError("Tu es déjà membre de cette entreprise.")

        if existing_membership.status == "pending":
            raise ValueError("Une demande est déjà en attente.")

        if existing_membership.status == "suspended":
            raise ValueError("Ton accès à cette entreprise est suspendu.")

    membership = Membership(
        user_id=user_id,
        organization_id=organization.id,
        role="learner",
        status="pending",
    )

    try:
        db.add(membership)
        db.commit()
        db.refresh(membership)
        return membership, organization

    except Exception:
        db.rollback()
        raise


def get_pending_requests(db: Session, organization_id):
    return (
        db.query(Membership, User)
        .join(User, Membership.user_id == User.id)
        .filter(
            Membership.organization_id == organization_id,
            Membership.status == "pending",
        )
        .all()
    )


def approve_membership(
    db: Session,
    membership_id,
    organization_id,
):
    membership = db.query(Membership).filter(
        Membership.id == membership_id,
        Membership.organization_id == organization_id,
        Membership.status == "pending",
    ).first()

    if not membership:
        raise ValueError("Demande introuvable ou déjà traitée.")

    membership.status = "active"

    try:
        db.commit()
        db.refresh(membership)
        return membership

    except Exception:
        db.rollback()
        raise


def reject_membership(
    db: Session,
    membership_id,
    organization_id,
):
    membership = db.query(Membership).filter(
        Membership.id == membership_id,
        Membership.organization_id == organization_id,
        Membership.status == "pending",
    ).first()

    if not membership:
        raise ValueError("Demande introuvable ou déjà traitée.")

    membership.status = "suspended"

    try:
        db.commit()
        db.refresh(membership)
        return membership

    except Exception:
        db.rollback()
        raise


def get_organization_members(db: Session, organization_id):
    results = (
        db.query(Membership, User)
        .join(User, Membership.user_id == User.id)
        .filter(Membership.organization_id == organization_id)
        .order_by(Membership.joined_at.desc())
        .all()
    )

    members = []

    for membership, user in results:
        members.append({
            "membership_id": str(membership.id),
            "user_id": str(user.id),
            "first_name": user.first_name,
            "last_name": user.last_name,
            "email": user.email,
            "role": membership.role,
            "status": membership.status,
            "joined_at": membership.joined_at,
        })

    return members


# Modifier le rôle d'un membre
