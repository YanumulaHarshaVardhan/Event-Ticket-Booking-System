"""Repository for Event database persistence and search queries."""

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.event import Event, EventCategory, normalize_event_code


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
