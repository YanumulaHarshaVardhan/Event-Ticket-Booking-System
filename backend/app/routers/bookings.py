"""Ticket booking, seat addition, booking history, and cancellation API routes."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.dependencies.auth import get_current_user, require_admin
from app.models.user import User
from app.repositories.booking_repository import BookingRepository
from app.schemas.booking import AddSeatsRequest, BookingResponse, BookTicketsRequest
from app.schemas.event import EventResponse
from app.services.booking_service import BookingService

router = APIRouter(prefix="/api", tags=["bookings"])


def get_booking_service(db: Annotated[Session, Depends(get_db)]) -> BookingService:
    """Provide a BookingService wired with a request-scoped BookingRepository."""
    return BookingService(booking_repository=BookingRepository(db))


@router.post(
    "/events/{event_id}/book",
    response_model=BookingResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Book tickets for an upcoming event",
)
def book_tickets(
    event_id: uuid.UUID,
    payload: BookTicketsRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    booking_service: Annotated[BookingService, Depends(get_booking_service)],
) -> BookingResponse:
    """Book one or more tickets atomically for an upcoming event."""
    booking = booking_service.book_tickets(
        user_id=current_user.id,
        event_id=event_id,
        tickets=payload.tickets,
    )
    return BookingResponse.from_booking(booking)


@router.post(
    "/events/{event_id}/add-seats",
    response_model=EventResponse,
    status_code=status.HTTP_200_OK,
    summary="Add available seats to an event (Admin only)",
)
def add_seats(
    event_id: uuid.UUID,
    payload: AddSeatsRequest,
    _admin: Annotated[User, Depends(require_admin)],
    booking_service: Annotated[BookingService, Depends(get_booking_service)],
) -> EventResponse:
    """Atomically increment available seats for an event."""
    event = booking_service.add_seats(event_id=event_id, seats=payload.seats)
    return EventResponse.model_validate(event)


@router.get(
    "/bookings/me",
    response_model=list[BookingResponse],
    status_code=status.HTTP_200_OK,
    summary="View logged-in user's bookings",
)
def list_my_bookings(
    current_user: Annotated[User, Depends(get_current_user)],
    booking_service: Annotated[BookingService, Depends(get_booking_service)],
) -> list[BookingResponse]:
    """Return all confirmed and cancelled bookings for the current user."""
    bookings = booking_service.list_my_bookings(user_id=current_user.id)
    return [BookingResponse.from_booking(booking) for booking in bookings]


@router.post(
    "/bookings/{booking_id}/cancel",
    response_model=BookingResponse,
    status_code=status.HTTP_200_OK,
    summary="Cancel a personal booking",
)
def cancel_booking(
    booking_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    booking_service: Annotated[BookingService, Depends(get_booking_service)],
) -> BookingResponse:
    """Cancel a booking owned by the current user before the event starts."""
    booking = booking_service.cancel_booking(user_id=current_user.id, booking_id=booking_id)
    return BookingResponse.from_booking(booking)
