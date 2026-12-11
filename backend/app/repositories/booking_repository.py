"""Repository for transactional Booking and seat-inventory persistence."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.booking import Booking
from app.models.event import Event


class BookingRepository:
    """Data-access layer for atomic Booking and Event seat mutations."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def get_event_for_update(self, event_id: uuid.UUID) -> Event | None:
        """Lock and fetch an active (non-deleted) Event row using SELECT FOR UPDATE."""
        stmt = (
            select(Event)
            .where(Event.id == event_id, Event.is_deleted.is_(False))
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return self._db.scalar(stmt)

    def get_booking_by_id(self, booking_id: uuid.UUID) -> Booking | None:
        """Fetch a booking without locking."""
        stmt = select(Booking).where(Booking.id == booking_id)
        return self._db.scalar(stmt)

    def get_booking_with_event_for_update(
        self, booking_id: uuid.UUID
    ) -> tuple[Booking, Event] | None:
        """Lock Event first and then Booking, refreshing any cached identity-map state."""
        initial = self.get_booking_by_id(booking_id)
        if initial is None:
            return None

        event = self._db.scalar(
            select(Event)
            .where(Event.id == initial.event_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        booking = self._db.scalar(
            select(Booking)
            .where(Booking.id == booking_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        if booking is None or event is None:
            return None
        return booking, event

    def list_by_user(self, user_id: uuid.UUID) -> list[Booking]:
        """Return all bookings for a user ordered newest first with eager-loaded Event."""
        stmt = (
            select(Booking)
            .options(joinedload(Booking.event))
            .where(Booking.user_id == user_id)
            .order_by(Booking.booked_at.desc())
        )
        return list(self._db.scalars(stmt).all())

    def save_booking_and_event(self, *, booking: Booking, event: Event) -> Booking:
        """Atomically persist booking and updated event seats inside one transaction."""
        self._db.add(booking)
        try:
            self._db.commit()
        except Exception:
            self._db.rollback()
            raise
        self._db.refresh(booking)
        self._db.refresh(event)
        booking.event = event
        return booking

    def commit_event_seat_addition(self, event: Event) -> Event:
        """Commit an atomic seat addition to an event."""
        try:
            self._db.commit()
        except Exception:
            self._db.rollback()
            raise
        self._db.refresh(event)
        return event
