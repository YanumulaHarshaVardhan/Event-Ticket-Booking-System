"""Event management and discovery API routes."""

import uuid
from datetime import UTC, date, datetime, time
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.dependencies.auth import get_current_user, require_admin
from app.models.event import EventCategory
from app.models.user import User
from app.repositories.event_repository import EventRepository
from app.schemas.event import (
    EventCreateRequest,
    EventMessageResponse,
    EventResponse,
    EventUpdateRequest,
)
from app.services.event_service import EventService

router = APIRouter(prefix="/api/events", tags=["events"])


def get_event_service(db: Annotated[Session, Depends(get_db)]) -> EventService:
    """Provide an EventService wired with a request-scoped EventRepository."""
    return EventService(event_repository=EventRepository(db))


def _parse_date_boundary(raw: str | None, *, is_end: bool) -> datetime | None:
    """Parse a date (YYYY-MM-DD) or timezone-aware ISO datetime into UTC."""
    if raw is None or not raw.strip():
        return None
    cleaned = raw.strip()
    if len(cleaned) == 10 and "T" not in cleaned and " " not in cleaned:
        try:
            parsed_date = date.fromisoformat(cleaned)
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Invalid date format. Use YYYY-MM-DD or ISO-8601 datetime with timezone.",
            ) from exc
        boundary_time = time.max if is_end else time.min
        return datetime.combine(parsed_date, boundary_time, tzinfo=UTC)

    try:
        parsed_dt = datetime.fromisoformat(cleaned)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Invalid datetime format. Use ISO-8601 datetime with timezone.",
        ) from exc
    if parsed_dt.tzinfo is None or parsed_dt.utcoffset() is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Date range timestamps must include timezone information.",
        )
    return parsed_dt.astimezone(UTC)


@router.post(
    "",
    response_model=EventResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new event (Admin only)",
)
def create_event(
    payload: EventCreateRequest,
    _admin: Annotated[User, Depends(require_admin)],
    event_service: Annotated[EventService, Depends(get_event_service)],
) -> EventResponse:
    """Create a new ticketed event."""
    event = event_service.create_event(payload)
    return EventResponse.model_validate(event)


@router.get(
    "",
    response_model=list[EventResponse],
    status_code=status.HTTP_200_OK,
    summary="List upcoming events",
)
def list_upcoming_events(
    _current_user: Annotated[User, Depends(get_current_user)],
    event_service: Annotated[EventService, Depends(get_event_service)],
) -> list[EventResponse]:
    """Return all upcoming events sorted chronologically."""
    events = event_service.list_upcoming_events()
    return [EventResponse.model_validate(event) for event in events]


def _parse_categories(raw_categories: list[str] | None) -> list[EventCategory] | None:
    """Parse single, comma-separated, or repeated category query params."""
    if not raw_categories:
        return None
    parsed: list[EventCategory] = []
    seen: set[EventCategory] = set()
    for raw in raw_categories:
        for token in raw.split(","):
            cleaned = token.strip().lower()
            if not cleaned:
                continue
            try:
                cat = EventCategory(cleaned)
            except ValueError as exc:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    detail="Invalid event category.",
                ) from exc
            if cat not in seen:
                seen.add(cat)
                parsed.append(cat)
    return parsed or None


@router.get(
    "/search",
    response_model=list[EventResponse],
    status_code=status.HTTP_200_OK,
    summary="Search and filter upcoming events",
)
def search_events(
    _current_user: Annotated[User, Depends(get_current_user)],
    event_service: Annotated[EventService, Depends(get_event_service)],
    name: str | None = None,
    venue: str | None = None,
    category: Annotated[list[str] | None, Query()] = None,
    start_date: str | None = None,
    end_date: str | None = None,
    min_price: Annotated[Decimal | None, Query(ge=Decimal("0.00"))] = None,
    max_price: Annotated[Decimal | None, Query(ge=Decimal("0.00"))] = None,
) -> list[EventResponse]:
    """Filter upcoming events by name, venue, categories, date range, or price range."""
    parsed_categories = _parse_categories(category)

    parsed_start = _parse_date_boundary(start_date, is_end=False)
    parsed_end = _parse_date_boundary(end_date, is_end=True)

    if parsed_start is not None and parsed_end is not None and parsed_start > parsed_end:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="start_date must not be after end_date.",
        )
    if min_price is not None and max_price is not None and min_price > max_price:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="min_price must not exceed max_price.",
        )

    events = event_service.search_upcoming_events(
        name=name,
        venue=venue,
        categories=parsed_categories,
        start_date=parsed_start,
        end_date=parsed_end,
        min_price=min_price,
        max_price=max_price,
    )
    return [EventResponse.model_validate(event) for event in events]


@router.put(
    "/{event_id}",
    response_model=EventResponse,
    status_code=status.HTTP_200_OK,
    summary="Update event details (Admin only)",
)
def update_event(
    event_id: uuid.UUID,
    payload: EventUpdateRequest,
    _admin: Annotated[User, Depends(require_admin)],
    event_service: Annotated[EventService, Depends(get_event_service)],
) -> EventResponse:
    """Replace an existing event's attributes."""
    event = event_service.update_event(event_id, payload)
    return EventResponse.model_validate(event)


@router.delete(
    "/{event_id}",
    response_model=EventMessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Delete an event (Admin only)",
)
def delete_event(
    event_id: uuid.UUID,
    _admin: Annotated[User, Depends(require_admin)],
    event_service: Annotated[EventService, Depends(get_event_service)],
) -> EventMessageResponse:
    """Delete an event (soft-deleting if historical bookings exist)."""
    event_service.delete_event(event_id)
    return EventMessageResponse(detail="Event deleted successfully")
