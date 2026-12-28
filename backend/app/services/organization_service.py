
import secrets
import string

from sqlalchemy.orm import Session

from app.models.organization import Organization
from app.models.membership import Membership


def generate_company_code(db: Session) -> str:
    alphabet = string.ascii_uppercase + string.digits

    while True:
        code = "FG-" + "".join(
            secrets.choice(alphabet) for _ in range(8)
        )

        existing = db.query(Organization).filter(
            Organization.company_code == code
        ).first()

        if not existing:
            return code


def create_organization(
    db: Session,
    user_id,
    name: str,
    industry: str | None = None,
    description: str | None = None,
):
    try:
        organization = Organization(
            name=name,
            industry=industry,
            description=description,
            company_code=generate_company_code(db),
        )

        db.add(organization)
        db.flush()

        membership = Membership(
            user_id=user_id,
            organization_id=organization.id,
            role="company_admin",
            status="active",
        )

        db.add(membership)
        db.commit()
        db.refresh(organization)

        return organization

    except Exception:
        db.rollback()
        raise
