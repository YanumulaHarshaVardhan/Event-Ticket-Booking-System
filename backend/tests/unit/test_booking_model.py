"""Unit tests for the Booking ORM model and database constraints."""

import uuid
from datetime import UTC, datetime
from decimal import Decimal

import pytest
from sqlalchemy import DateTime, Numeric

from app.models.booking import Booking, BookingStatus


@pytest.mark.unit
def test_booking_status_enum_values() -> None:
    """BookingStatus supports CONFIRMED and CANCELLED."""
    assert [s.value for s in BookingStatus] == ["CONFIRMED", "CANCELLED"]


@pytest.mark.unit
def test_booking_model_columns_constraints_and_defaults() -> None:
    """Booking stores Decimal historical totals, UTC timestamps, and positive ticket checks."""
    booking = Booking(
        user_id=uuid.uuid4(),
        event_id=uuid.uuid4(),
        tickets=2,
        ticket_price_at_booking=Decimal("999.00"),
        total_price=Decimal("1998.00"),
    )

    assert booking.status == BookingStatus.CONFIRMED
    assert booking.cancelled_at is None
    assert isinstance(booking.total_price, Decimal)

    table = Booking.__table__
    assert table.name == "bookings"
    assert table.c.id.primary_key is True
    assert isinstance(table.c.ticket_price_at_booking.type, Numeric)
    assert isinstance(table.c.total_price.type, Numeric)
    assert isinstance(table.c.booked_at.type, DateTime)
    assert table.c.booked_at.type.timezone is True

    fk_targets = {fk.target_fullname for fk in table.foreign_keys}
    assert fk_targets == {"users.id", "events.id"}

    constraint_names = {c.name for c in table.constraints if c.name}
    assert "ck_bookings_tickets_positive" in constraint_names
    assert "ck_bookings_total_price_nonnegative" in constraint_names

    default_booked = table.c.booked_at.default.arg(None)
    assert isinstance(default_booked, datetime)
    assert default_booked.tzinfo == UTC
