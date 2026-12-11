"""Pydantic request and response schemas for ticket bookings and seat additions."""

import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, StrictInt

from app.models.booking import Booking, BookingStatus
from app.models.event import EventCategory


class BookTicketsRequest(BaseModel):
    """Payload for booking tickets on an upcoming event."""

    model_config = ConfigDict(extra="forbid")

    tickets: StrictInt = Field(..., ge=1)


class AddSeatsRequest(BaseModel):
    """Admin payload for adding seats to an event."""

    model_config = ConfigDict(extra="forbid")

    seats: StrictInt = Field(..., ge=1)


class BookingResponse(BaseModel):
    """Serialized booking record including snapshot event metadata."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    event_id: uuid.UUID
    tickets: int
    ticket_price_at_booking: Decimal
    total_price: Decimal
    status: BookingStatus
    booked_at: datetime
    cancelled_at: datetime | None = None
    event_code: str | None = None
    event_name: str | None = None
    event_venue: str | None = None
    event_category: EventCategory | None = None
    event_datetime: datetime | None = None
    event_is_deleted: bool | None = None

    @classmethod
    def from_booking(cls, booking: Booking) -> "BookingResponse":
        """Build a BookingResponse including linked Event details when loaded."""
        event = booking.event
        return cls(
            id=booking.id,
            event_id=booking.event_id,
            tickets=booking.tickets,
            ticket_price_at_booking=booking.ticket_price_at_booking,
            total_price=booking.total_price,
            status=booking.status,
            booked_at=booking.booked_at,
            cancelled_at=booking.cancelled_at,
            event_code=event.event_code if event is not None else None,
            event_name=event.name if event is not None else None,
            event_venue=event.venue if event is not None else None,
            event_category=event.category if event is not None else None,
            event_datetime=event.event_datetime if event is not None else None,
            event_is_deleted=event.is_deleted if event is not None else None,
        )
