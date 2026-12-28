
import uuid
from datetime import datetime

from sqlalchemy import String, Text, DateTime, func, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Organization(Base):
    __tablename__ = "organizations"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    name: Mapped[str] = mapped_column(
        String(200), nullable=False
    )

    logo: Mapped[str | None] = mapped_column(
        String(500), nullable=True
    )

    industry: Mapped[str | None] = mapped_column(
        String(100), nullable=True
    )

    description: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )

    company_code: Mapped[str] = mapped_column(
        String(50), unique=True, index=True, nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    memberships: Mapped[list["Membership"]] = relationship(
        back_populates="organization",
        cascade="all, delete-orphan"
    )
