"""Business logic for event creation, listing, searching, updating, and deletion."""

from datetime import UTC, datetime

from sqlalchemy.exc import IntegrityError

from app.core.exceptions import ConflictError
from app.core.logging import get_logger
from app.models.event import Event
from app.repositories.event_repository import EventRepository
from app.schemas.event import EventCreateRequest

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
