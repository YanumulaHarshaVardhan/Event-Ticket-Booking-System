"""Event database model and category enumeration."""

import enum
import uuid
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

import sqlalchemy as sa
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Enum,
    Index,
    Integer,
    Numeric,
    String,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class EventCategory(enum.StrEnum):
    """Supported event categories."""

    CONCERT = "concert"
    CONFERENCE = "conference"
    SPORTS = "sports"
    THEATRE = "theatre"


def normalize_event_code(code: str) -> str:
    """Trim surrounding whitespace from an event code while preserving casing."""
    return code.strip()


def _utc_now() -> datetime:
    return datetime.now(UTC)


class Event(Base):
    """Persistent ticketed event entity."""

    __tablename__ = "events"
    __table_args__ = (
        Index("ix_events_event_code_lower", sa.func.lower(sa.column("event_code")), unique=True),
        CheckConstraint("char_length(trim(event_code)) > 0", name="ck_events_code_not_blank"),
        CheckConstraint("char_length(trim(name)) > 0", name="ck_events_name_not_blank"),
        CheckConstraint("char_length(trim(venue)) > 0", name="ck_events_venue_not_blank"),
        CheckConstraint("ticket_price >= 0", name="ck_events_ticket_price_nonnegative"),
        CheckConstraint("available_seats >= 0", name="ck_events_available_seats_nonnegative"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    event_code: Mapped[str] = mapped_column(String(50), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    venue: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    category: Mapped[EventCategory] = mapped_column(
        Enum(
            EventCategory,
            name="event_category",
            native_enum=True,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        nullable=False,
        index=True,
    )
    event_datetime: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
    )
    ticket_price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    available_seats: Mapped[int] = mapped_column(Integer, nullable=False)
    is_deleted: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=sa.false(),
    )
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utc_now,
        server_default=sa.func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utc_now,
        onupdate=_utc_now,
        server_default=sa.func.now(),
    )

    def __init__(self, **kwargs: Any) -> None:
        kwargs.setdefault("is_deleted", False)
        super().__init__(**kwargs)
