"""User database model and role definitions."""

import enum
import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import CheckConstraint, DateTime, Enum, String, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class UserRole(enum.StrEnum):
    """Supported application user roles."""

    CUSTOMER = "CUSTOMER"
    ADMIN = "ADMIN"


def normalize_email(email: str) -> str:
    """Normalize email addresses consistently before persistence or lookup."""
    return email.strip().lower()


def _utc_now() -> datetime:
    return datetime.now(UTC)


class User(Base):
    """Persistent user account entity."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("char_length(trim(name)) > 0", name="ck_users_name_not_blank"),
        CheckConstraint("email = lower(email)", name="ck_users_email_lowercase"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(
        Enum(UserRole, name="user_role", native_enum=True),
        nullable=False,
        default=UserRole.CUSTOMER,
        server_default=UserRole.CUSTOMER.value,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utc_now,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utc_now,
        onupdate=_utc_now,
        server_default=func.now(),
    )

    def __init__(self, **kwargs: Any) -> None:
        kwargs.setdefault("role", UserRole.CUSTOMER)
        super().__init__(**kwargs)
