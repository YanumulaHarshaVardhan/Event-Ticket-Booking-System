"""Repository for Event database persistence and search queries."""

import uuid
from datetime import datetime
from decimal import Decimal

import sqlalchemy as sa
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.event import Event, EventCategory, normalize_event_code


def _escape_like(value: str) -> str:
    """Escape LIKE wildcard characters so user search input is treated literally."""
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


class EventRepository:
    """Data-access layer for Event entities."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def get_by_id(self, event_id: uuid.UUID, *, include_deleted: bool = False) -> Event | None:
        """Fetch an event by ID, excluding soft-deleted events by default."""
        stmt = select(Event).where(Event.id == event_id)
        if not include_deleted:
            stmt = stmt.where(Event.is_deleted.is_(False))
        return self._db.scalar(stmt)

    def get_by_event_code(self, event_code: str) -> Event | None:
        """Fetch an event case-insensitively by event code."""
        target = normalize_event_code(event_code).lower()
        stmt = select(Event).where(func.lower(Event.event_code) == target)
        return self._db.scalar(stmt)

    def create(
        self,
        *,
        event_code: str,
        name: str,
        venue: str,
        category: EventCategory,
        event_datetime: datetime,
        ticket_price: Decimal,
        available_seats: int,
    ) -> Event:
        """Persist a new event and roll back if a constraint is violated."""
        event = Event(
            event_code=normalize_event_code(event_code),
            name=name,
            venue=venue,
            category=category,
            event_datetime=event_datetime,
            ticket_price=ticket_price,
            available_seats=available_seats,
        )
        self._db.add(event)
        try:
            self._db.commit()
        except IntegrityError:
            self._db.rollback()
            raise
        self._db.refresh(event)
        return event

    def list_upcoming(self, *, now: datetime) -> list[Event]:
        """Return all non-deleted upcoming events ordered by event_datetime."""
        stmt = (
            select(Event)
            .where(Event.is_deleted.is_(False), Event.event_datetime >= now)
            .order_by(Event.event_datetime.asc())
        )
        return list(self._db.scalars(stmt).all())

    def search_upcoming(
        self,
        *,
        now: datetime,
        name: str | None = None,
        venue: str | None = None,
        category: EventCategory | None = None,
        categories: list[EventCategory] | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        min_price: Decimal | None = None,
        max_price: Decimal | None = None,
    ) -> list[Event]:
        """Search upcoming non-deleted events using parameterized filters."""
        stmt = select(Event).where(Event.is_deleted.is_(False), Event.event_datetime >= now)

        if name and name.strip():
            pattern = f"%{_escape_like(name.strip())}%"
            stmt = stmt.where(Event.name.ilike(pattern, escape="\\"))
        if venue and venue.strip():
            pattern = f"%{_escape_like(venue.strip())}%"
            stmt = stmt.where(Event.venue.ilike(pattern, escape="\\"))
        if categories:
            stmt = stmt.where(Event.category.in_(categories))
        elif category is not None:
            stmt = stmt.where(Event.category == category)
        if start_date is not None:
            stmt = stmt.where(Event.event_datetime >= start_date)
        if end_date is not None:
            stmt = stmt.where(Event.event_datetime <= end_date)
        if min_price is not None:
            stmt = stmt.where(Event.ticket_price >= min_price)
        if max_price is not None:
            stmt = stmt.where(Event.ticket_price <= max_price)

        stmt = stmt.order_by(Event.event_datetime.asc())
        return list(self._db.scalars(stmt).all())

    def update(self, event: Event) -> Event:
        """Persist updates to an existing event."""
        try:
            self._db.commit()
        except IntegrityError:
            self._db.rollback()
            raise
        self._db.refresh(event)
        return event

    def has_bookings(self, event_id: uuid.UUID) -> bool:
        """Check whether the event has any linked booking records."""
        bookings_table = self._db.execute(sa.text("SELECT to_regclass('public.bookings')")).scalar()
        if not bookings_table:
            return False
        exists_stmt = sa.text("SELECT EXISTS (SELECT 1 FROM bookings WHERE event_id = :event_id)")
        return bool(self._db.execute(exists_stmt, {"event_id": event_id}).scalar())

    def soft_delete(self, event: Event, *, deleted_at: datetime) -> Event:
        """Mark an event as deleted while preserving booking history."""
        event.is_deleted = True
        event.deleted_at = deleted_at
        self._db.commit()
        self._db.refresh(event)
        return event

    def hard_delete(self, event: Event) -> None:
        """Permanently delete an unbooked event."""
        self._db.delete(event)
        self._db.commit()
