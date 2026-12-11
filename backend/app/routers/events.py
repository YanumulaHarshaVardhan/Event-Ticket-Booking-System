"""Event management and discovery API routes."""

from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.dependencies.auth import get_current_user, require_admin
from app.models.user import User
from app.repositories.event_repository import EventRepository
from app.schemas.event import EventCreateRequest, EventResponse
from app.services.event_service import EventService

router = APIRouter(prefix="/api/events", tags=["events"])


def get_event_service(db: Annotated[Session, Depends(get_db)]) -> EventService:
    """Provide an EventService wired with a request-scoped EventRepository."""
    return EventService(event_repository=EventRepository(db))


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
