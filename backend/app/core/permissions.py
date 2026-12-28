
from uuid import UUID

from fastapi import Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user

from app.models.membership import Membership
from app.models.user import User


def require_organization_role(*allowed_roles: str):

    def role_checker(
        organization_id: UUID,
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
    ):

        membership = db.query(Membership).filter(
            Membership.user_id == current_user.id,
            Membership.organization_id == organization_id,
            Membership.status == "active",
            Membership.role.in_(allowed_roles),
        ).first()

        if not membership:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Tu n'as pas les permissions nécessaires."
            )

        return membership

    return role_checker
