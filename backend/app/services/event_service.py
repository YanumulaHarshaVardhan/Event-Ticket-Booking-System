"""Business logic for event creation, listing, searching, updating, and deletion."""

import uuid
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy.exc import IntegrityError

from app.core.exceptions import ConflictError, NotFoundError
from app.core.logging import get_logger
from app.models.event import Event, EventCategory
from app.repositories.event_repository import EventRepository
from app.schemas.event import EventCreateRequest, EventUpdateRequest

logger = get_logger("event_service")


class EventService:
    """Coordinates event management and query workflows."""

    def __init__(self, event_repository: EventRepository) -> None:
        self._events = event_repository

    def create_event(self, payload: EventCreateRequest) -> Event:
        """Create a new event while enforcing unique event codes."""
        if self._events.get_by_event_code(payload.event_code) is not None:
            raise ConflictError("Event code already exists")

        try:
            event = self._events.create(
                event_code=payload.event_code,
                name=payload.name,
                venue=payload.venue,
                category=payload.category,
                event_datetime=payload.event_datetime,
                ticket_price=payload.ticket_price,
                available_seats=payload.available_seats,
            )
        except IntegrityError as exc:
            raise ConflictError("Event code already exists") from exc

        logger.info(
            "Created event event_id=%s code=%s",
            event.id,
            event.event_code,
            extra={"event": "events.create"},
        )
        return event

    def list_upcoming_events(self) -> list[Event]:
        """Return all upcoming non-deleted events sorted by start time."""
        return self._events.list_upcoming(now=datetime.now(UTC))

    def search_upcoming_events(
        self,
        *,
        name: str | None = None,
        venue: str | None = None,
        category: EventCategory | None = None,
        categories: list[EventCategory] | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        min_price: Decimal | None = None,
        max_price: Decimal | None = None,
    ) -> list[Event]:
        """Search upcoming events using validated optional filters."""
        return self._events.search_upcoming(
            now=datetime.now(UTC),
            name=name,
            venue=venue,
            category=category,
            categories=categories,
            start_date=start_date,
            end_date=end_date,
            min_price=min_price,
            max_price=max_price,
        )

    def update_event(self, event_id: uuid.UUID, payload: EventUpdateRequest) -> Event:
        """Replace an existing event's details while preserving unique event_code."""
        event = self._events.get_by_id(event_id)
        if event is None:
            raise NotFoundError("Event not found")

        existing = self._events.get_by_event_code(payload.event_code)
        if existing is not None and existing.id != event.id:
            raise ConflictError("Event code already exists")

        event.event_code = payload.event_code
        event.name = payload.name
        event.venue = payload.venue
        event.category = payload.category
        event.event_datetime = payload.event_datetime
        event.ticket_price = payload.ticket_price
        event.available_seats = payload.available_seats

        try:
            updated = self._events.update(event)
        except IntegrityError as exc:
            raise ConflictError("Event code already exists") from exc

        logger.info(
            "Updated event event_id=%s code=%s",
            updated.id,
            updated.event_code,
            extra={"event": "events.update"},
        )
        return updated

    def delete_event(self, event_id: uuid.UUID) -> None:
        """Delete an event, soft-deleting when historical bookings exist."""
        event = self._events.get_by_id(event_id)
        if event is None:
            raise NotFoundError("Event not found")

        if self._events.has_bookings(event.id):
            self._events.soft_delete(event, deleted_at=datetime.now(UTC))
            logger.info(
                "Soft-deleted event with booking history event_id=%s",
                event.id,
                extra={"event": "events.soft_delete"},
            )
            return

        self._events.hard_delete(event)
        logger.info(
            "Deleted unbooked event event_id=%s",
            event.id,
            extra={"event": "events.delete"},
        )
