"""Pydantic request and response schemas for events."""

import uuid
from datetime import UTC, datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StrictInt, StrictStr, field_validator

from app.models.event import EventCategory, normalize_event_code


def _strip_non_blank(value: str, field_label: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError(f"{field_label} must not be empty or whitespace-only.")
    return cleaned


class EventBaseRequest(BaseModel):
    """Shared validated fields for event creation and replacement."""

    model_config = ConfigDict(extra="forbid")

    event_code: StrictStr = Field(..., min_length=1, max_length=50)
    name: StrictStr = Field(..., min_length=1, max_length=200)
    venue: StrictStr = Field(..., min_length=1, max_length=200)
    category: EventCategory
    event_datetime: datetime
    ticket_price: Annotated[
        Decimal,
        Field(..., ge=Decimal("0.00"), max_digits=10, decimal_places=2),
    ]
    available_seats: StrictInt = Field(..., ge=0)

    @field_validator("event_code")
    @classmethod
    def validate_event_code(cls, value: str) -> str:
        return normalize_event_code(_strip_non_blank(value, "Event code"))

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        return _strip_non_blank(value, "Event name")

    @field_validator("venue")
    @classmethod
    def validate_venue(cls, value: str) -> str:
        return _strip_non_blank(value, "Venue")

    @field_validator("category", mode="before")
    @classmethod
    def normalize_category(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip().lower()
        return value

    @field_validator("event_datetime")
    @classmethod
    def require_timezone_aware_datetime(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("event_datetime must include timezone information.")
        return value.astimezone(UTC)

    @field_validator("ticket_price", mode="before")
    @classmethod
    def reject_boolean_price(cls, value: object) -> object:
        if isinstance(value, bool):
            raise ValueError("ticket_price must be a decimal number, not a boolean.")
        return value


class EventCreateRequest(EventBaseRequest):
    """Payload for creating a new event."""


class EventUpdateRequest(EventBaseRequest):
    """Payload for replacing an existing event via PUT."""


class EventMessageResponse(BaseModel):
    """Simple operational status message for event actions."""

    detail: str


class EventResponse(BaseModel):
    """Serialized event details returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    event_code: str
    name: str
    venue: str
    category: EventCategory
    event_datetime: datetime
    ticket_price: Decimal
    available_seats: int
    created_at: datetime | None = None
    updated_at: datetime | None = None
