
"""remove trainer role

Revision ID: 975979c75318
Revises: 6411b753f093
"""

from typing import Sequence, Union

from alembic import op


revision: str = "975979c75318"
down_revision: Union[str, Sequence[str], None] = "6411b753f093"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Convertir les anciens formateurs en employés.
    op.execute(
        """
        UPDATE memberships
        SET role = 'learner'
        WHERE role = 'trainer'
        """
    )

    # Remplacer la contrainte des rôles.
    op.drop_constraint(
        "ck_membership_role",
        "memberships",
        type_="check",
    )

    op.create_check_constraint(
        "ck_membership_role",
        "memberships",
        "role IN ('company_admin', 'learner')",
    )


def downgrade() -> None:
    # Restaurer l'ancienne contrainte.
    op.drop_constraint(
        "ck_membership_role",
        "memberships",
        type_="check",
    )

    op.create_check_constraint(
        "ck_membership_role",
        "memberships",
        "role IN ('company_admin', 'trainer', 'learner')",
    )

    # Les rôles trainer d'origine ne peuvent pas être reconstitués.
