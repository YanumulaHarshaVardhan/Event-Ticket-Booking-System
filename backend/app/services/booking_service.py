"""Business logic for ticket booking, seat additions, booking history, and cancellation."""

import uuid
from datetime import UTC, datetime
from decimal import Decimal

from app.core.exceptions import (
    AuthorizationError,
    BadRequestError,
    ConflictError,
    NotFoundError,
)
from app.core.logging import get_logger
from app.models.booking import Booking, BookingStatus
from app.models.event import Event
from app.repositories.booking_repository import BookingRepository

logger = get_logger("booking_service")


class BookingService:
    """Coordinates atomic booking, seat-management, and cancellation workflows."""

    def __init__(self, booking_repository: BookingRepository) -> None:
        self._repo = booking_repository

    def book_tickets(self, *, user_id: uuid.UUID, event_id: uuid.UUID, tickets: int) -> Booking:
        """Atomically lock event, validate business rules, decrement seats, and create booking."""
        now = datetime.now(UTC)
        event = self._repo.get_event_for_update(event_id)
        if event is None:
            raise NotFoundError("Event not found")

        if event.event_datetime <= now:
            raise BadRequestError("Cannot book tickets for past or already-started events")

        if event.available_seats < tickets:
            raise ConflictError("Not enough available seats")

        total_price = (event.ticket_price * Decimal(tickets)).quantize(Decimal("0.01"))
        event.available_seats -= tickets

        booking = Booking(
            user_id=user_id,
            event_id=event.id,
            tickets=tickets,
            ticket_price_at_booking=event.ticket_price,
            total_price=total_price,
            status=BookingStatus.CONFIRMED,
            booked_at=now,
        )
        saved = self._repo.save_booking_and_event(booking=booking, event=event)
        logger.info(
            "Booked tickets booking_id=%s event_id=%s user_id=%s tickets=%s",
            saved.id,
            event.id,
            user_id,
            tickets,
            extra={"event": "bookings.create"},
        )
        return saved

    def add_seats(self, *, event_id: uuid.UUID, seats: int) -> Event:
        """Atomically add seats to an active event under row-level lock."""
        event = self._repo.get_event_for_update(event_id)
        if event is None:
            raise NotFoundError("Event not found")

        event.available_seats += seats
        updated = self._repo.commit_event_seat_addition(event)
        logger.info(
            "Added seats event_id=%s added=%s available_seats=%s",
            updated.id,
            seats,
            updated.available_seats,
            extra={"event": "events.add_seats"},
        )
        return updated

    def list_my_bookings(self, *, user_id: uuid.UUID) -> list[Booking]:
        """Return all bookings belonging to the authenticated user."""
        return self._repo.list_by_user(user_id)

    def cancel_booking(self, *, user_id: uuid.UUID, booking_id: uuid.UUID) -> Booking:
        """Atomically verify ownership, recheck status/start time, cancel, and restore seats."""
        initial = self._repo.get_booking_by_id(booking_id)
        if initial is None:
            raise NotFoundError("Booking not found")
        if initial.user_id != user_id:
            raise AuthorizationError("You can only cancel your own bookings")

        locked = self._repo.get_booking_with_event_for_update(booking_id)
        if locked is None:
            raise NotFoundError("Booking not found")

        booking, event = locked
        if booking.user_id != user_id:
            raise AuthorizationError("You can only cancel your own bookings")

        if booking.status == BookingStatus.CANCELLED:
            raise ConflictError("Booking is already cancelled")

        now = datetime.now(UTC)
        if event.event_datetime <= now:
            raise BadRequestError("Cannot cancel a booking after the event has started")

        booking.status = BookingStatus.CANCELLED
        booking.cancelled_at = now
        event.available_seats += booking.tickets

        saved = self._repo.save_booking_and_event(booking=booking, event=event)
        logger.info(
            "Cancelled booking_id=%s event_id=%s restored_tickets=%s",
            saved.id,
            event.id,
            saved.tickets,
            extra={"event": "bookings.cancel"},
        )
        return saved
