"""Unit tests for the Event ORM model and database constraints."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import DateTime, Numeric

from app.models.event import Event, EventCategory


@pytest.mark.unit
def test_event_category_enum_values() -> None:
    """EventCategory supports concert, conference, sports, and theatre."""
    assert [c.value for c in EventCategory] == [
        "concert",
        "conference",
        "sports",
        "theatre",
    ]


@pytest.mark.unit
def test_event_model_columns_types_and_constraints() -> None:
    """Event uses fixed-precision Numeric price, UTC datetimes, and safety constraints."""
    event = Event(
        event_code="EVT-001",
        name="Summer Music Fest",
        venue="Bengaluru Convention Centre",
        category=EventCategory.CONCERT,
        event_datetime=datetime.now(UTC) + timedelta(days=10),
        ticket_price=Decimal("999.00"),
        available_seats=100,
    )

    assert event.is_deleted is False
    assert event.deleted_at is None
    assert isinstance(event.ticket_price, Decimal)

    table = Event.__table__
    assert table.name == "events"
    assert table.c.id.primary_key is True
    assert isinstance(table.c.ticket_price.type, Numeric)
    assert table.c.ticket_price.type.precision == 10
    assert table.c.ticket_price.type.scale == 2
    assert isinstance(table.c.event_datetime.type, DateTime)
    assert table.c.event_datetime.type.timezone is True

    constraint_names = {c.name for c in table.constraints if c.name}
    assert "ck_events_ticket_price_nonnegative" in constraint_names
    assert "ck_events_available_seats_nonnegative" in constraint_names
    index_names = {idx.name for idx in table.indexes}
    assert "ix_events_event_code_lower" in index_names
