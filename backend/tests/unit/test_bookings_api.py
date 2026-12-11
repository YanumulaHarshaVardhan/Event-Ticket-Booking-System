"""Unit and API tests for ticket booking, add-seats, My Bookings, and cancellation."""

import uuid
from collections.abc import Generator
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.core.security import create_access_token, hash_password
from app.dependencies.auth import get_user_repository
from app.main import create_app
from app.models.booking import Booking, BookingStatus
from app.models.event import Event, EventCategory
from app.models.user import UserRole
from app.repositories.booking_repository import BookingRepository
from app.routers.bookings import get_booking_service
from app.routers.events import get_event_service
from app.services.booking_service import BookingService
from app.services.event_service import EventService
from tests.unit.test_auth_register import FakeUserRepository
from tests.unit.test_events_api import FakeEventRepository


class FakeBookingRepository(BookingRepository):
    """In-memory booking repository supporting atomic rollback simulation."""

    def __init__(self, event_repo: FakeEventRepository, fail_on_save: bool = False) -> None:
        self._event_repo = event_repo
        self._bookings: dict[uuid.UUID, Booking] = {}
        self._fail_on_save = fail_on_save

    def get_event_for_update(self, event_id: uuid.UUID) -> Event | None:
        return self._event_repo.get_by_id(event_id, include_deleted=False)

    def get_booking_by_id(self, booking_id: uuid.UUID) -> Booking | None:
        return self._bookings.get(booking_id)

    def get_booking_with_event_for_update(
        self, booking_id: uuid.UUID
    ) -> tuple[Booking, Event] | None:
        booking = self._bookings.get(booking_id)
        if booking is None:
            return None
        event = self._event_repo.get_by_id(booking.event_id, include_deleted=True)
        assert event is not None
        return booking, event

    def list_by_user(self, user_id: uuid.UUID) -> list[Booking]:
        return sorted(
            [b for b in self._bookings.values() if b.user_id == user_id],
            key=lambda b: b.booked_at,
            reverse=True,
        )

    def save_booking_and_event(self, *, booking: Booking, event: Event) -> Booking:
        if self._fail_on_save:
            raise RuntimeError("Simulated DB failure")
        if booking.id is None:
            booking.id = uuid.uuid4()
        booking.event = event
        self._bookings[booking.id] = booking
        self._event_repo._events_with_bookings.add(event.id)
        return booking

    def commit_event_seat_addition(self, event: Event) -> Event:
        self._event_repo._events[event.id] = event
        return event


def _setup_booking_clients(
    *,
    fail_on_save: bool = False,
) -> Generator[
    tuple[TestClient, FakeEventRepository, FakeBookingRepository, dict[str, str]],
    None,
    None,
]:
    user_repo = FakeUserRepository()
    admin = user_repo.create(
        name="Admin",
        email="admin@example.com",
        password_hash=hash_password("AdminPass123!"),
        role=UserRole.ADMIN,
    )
    cust_a = user_repo.create(
        name="Customer A",
        email="cust.a@example.com",
        password_hash=hash_password("CustPass123!"),
        role=UserRole.CUSTOMER,
    )
    cust_b = user_repo.create(
        name="Customer B",
        email="cust.b@example.com",
        password_hash=hash_password("CustPass123!"),
        role=UserRole.CUSTOMER,
    )
    settings = get_settings()
    tokens = {
        "admin": create_access_token(str(admin.id), "ADMIN", settings),
        "cust_a": create_access_token(str(cust_a.id), "CUSTOMER", settings),
        "cust_b": create_access_token(str(cust_b.id), "CUSTOMER", settings),
    }

    event_repo = FakeEventRepository()
    booking_repo = FakeBookingRepository(event_repo=event_repo, fail_on_save=fail_on_save)

    app = create_app()
    app.dependency_overrides[get_user_repository] = lambda: user_repo
    app.dependency_overrides[get_event_service] = lambda: EventService(event_repository=event_repo)
    app.dependency_overrides[get_booking_service] = lambda: BookingService(
        booking_repository=booking_repo
    )
    yield TestClient(app), event_repo, booking_repo, tokens
    app.dependency_overrides.clear()


@pytest.mark.unit
def test_book_tickets_success_reduces_seats_and_preserves_historical_price() -> None:
    """Booking deducts seats, computes Decimal total, and keeps price after event update."""
    for client, event_repo, _, tokens in _setup_booking_clients():
        event = event_repo.create(
            event_code="BOOK-1",
            name="Rock Live",
            venue="Arena",
            category=EventCategory.CONCERT,
            event_datetime=datetime.now(UTC) + timedelta(days=10),
            ticket_price=Decimal("999.00"),
            available_seats=10,
        )
        cust_headers = {"Authorization": f"Bearer {tokens['cust_a']}"}
        admin_headers = {"Authorization": f"Bearer {tokens['admin']}"}

        resp = client.post(
            f"/api/events/{event.id}/book",
            json={"tickets": 2},
            headers=cust_headers,
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["event_id"] == str(event.id)
        assert data["tickets"] == 2
        assert Decimal(str(data["total_price"])) == Decimal("1998.00")
        assert data["status"] == "CONFIRMED"
        assert event.available_seats == 8

        # Admin raises event ticket price; existing booking must retain historical total
        client.put(
            f"/api/events/{event.id}",
            json={
                "event_code": "BOOK-1",
                "name": "Rock Live",
                "venue": "Arena",
                "category": "concert",
                "event_datetime": (datetime.now(UTC) + timedelta(days=10)).isoformat(),
                "ticket_price": "1500.00",
                "available_seats": 8,
            },
            headers=admin_headers,
        )

        my_bookings = client.get("/api/bookings/me", headers=cust_headers)
        assert my_bookings.status_code == 200
        items = my_bookings.json()
        assert len(items) == 1
        assert Decimal(str(items[0]["total_price"])) == Decimal("1998.00")
        assert items[0]["event_name"] == "Rock Live"


@pytest.mark.unit
def test_book_tickets_rejects_invalid_quantities_past_and_insufficient_seats() -> None:
    """Invalid ticket counts, past events, sold-out, and excess seats do not alter seats."""
    for client, event_repo, _, tokens in _setup_booking_clients():
        upcoming = event_repo.create(
            event_code="BOOK-2",
            name="Sports Finals",
            venue="Stadium",
            category=EventCategory.SPORTS,
            event_datetime=datetime.now(UTC) + timedelta(days=5),
            ticket_price=Decimal("500.00"),
            available_seats=3,
        )
        past = event_repo.create(
            event_code="PAST-2",
            name="Old Play",
            venue="Theatre",
            category=EventCategory.THEATRE,
            event_datetime=datetime.now(UTC) - timedelta(seconds=1),
            ticket_price=Decimal("300.00"),
            available_seats=20,
        )
        headers = {"Authorization": f"Bearer {tokens['cust_a']}"}

        assert (
            client.post(f"/api/events/{upcoming.id}/book", json={"tickets": 2}).status_code == 401
        )

        for bad_payload in [
            {"tickets": 0},
            {"tickets": -2},
            {"tickets": 1.5},
            {"tickets": True},
            {"tickets": "2"},
            {},
        ]:
            resp = client.post(
                f"/api/events/{upcoming.id}/book",
                json=bad_payload,
                headers=headers,
            )
            assert resp.status_code == 422

        assert (
            client.post(
                f"/api/events/{upcoming.id}/book",
                json={"tickets": 4},
                headers=headers,
            ).status_code
            == 409
        )
        assert (
            client.post(
                f"/api/events/{past.id}/book",
                json={"tickets": 1},
                headers=headers,
            ).status_code
            == 400
        )
        assert (
            client.post(
                f"/api/events/{uuid.uuid4()}/book",
                json={"tickets": 1},
                headers=headers,
            ).status_code
            == 404
        )
        assert upcoming.available_seats == 3
        assert past.available_seats == 20


@pytest.mark.unit
def test_add_seats_admin_only_and_validates_positive_int() -> None:
    """Admin can add positive integer seats; customers and invalid payloads are rejected."""
    for client, event_repo, _, tokens in _setup_booking_clients():
        event = event_repo.create(
            event_code="SEATS-1",
            name="Conference",
            venue="Convention Hall",
            category=EventCategory.CONFERENCE,
            event_datetime=datetime.now(UTC) + timedelta(days=8),
            ticket_price=Decimal("100.00"),
            available_seats=10,
        )
        admin_headers = {"Authorization": f"Bearer {tokens['admin']}"}
        cust_headers = {"Authorization": f"Bearer {tokens['cust_a']}"}

        assert (
            client.post(f"/api/events/{event.id}/add-seats", json={"seats": 50}).status_code == 401
        )
        assert (
            client.post(
                f"/api/events/{event.id}/add-seats",
                json={"seats": 50},
                headers=cust_headers,
            ).status_code
            == 403
        )

        for bad_seats in [0, -10, 2.5, True]:
            assert (
                client.post(
                    f"/api/events/{event.id}/add-seats",
                    json={"seats": bad_seats},
                    headers=admin_headers,
                ).status_code
                == 422
            )

        ok = client.post(
            f"/api/events/{event.id}/add-seats",
            json={"seats": 50},
            headers=admin_headers,
        )
        assert ok.status_code == 200
        assert ok.json()["available_seats"] == 60
        assert event.available_seats == 60


@pytest.mark.unit
def test_my_bookings_isolation_and_cancellation_rules() -> None:
    """Users only see and cancel their own future CONFIRMED bookings; seats restore once."""
    for client, event_repo, _, tokens in _setup_booking_clients():
        future_event = event_repo.create(
            event_code="CANC-1",
            name="Theatre Gala",
            venue="Grand Stage",
            category=EventCategory.THEATRE,
            event_datetime=datetime.now(UTC) + timedelta(days=6),
            ticket_price=Decimal("400.00"),
            available_seats=10,
        )
        cust_a_headers = {"Authorization": f"Bearer {tokens['cust_a']}"}
        cust_b_headers = {"Authorization": f"Bearer {tokens['cust_b']}"}
        admin_headers = {"Authorization": f"Bearer {tokens['admin']}"}

        assert client.get("/api/bookings/me", headers=cust_b_headers).json() == []

        book_resp = client.post(
            f"/api/events/{future_event.id}/book",
            json={"tickets": 3},
            headers=cust_a_headers,
        )
        booking_id = book_resp.json()["id"]
        assert future_event.available_seats == 7

        # Customer B cannot see or cancel Customer A's booking; Admin cannot bypass ownership
        assert client.get("/api/bookings/me", headers=cust_b_headers).json() == []
        assert (
            client.post(f"/api/bookings/{booking_id}/cancel", headers=cust_b_headers).status_code
            == 403
        )
        assert (
            client.post(f"/api/bookings/{booking_id}/cancel", headers=admin_headers).status_code
            == 403
        )

        # Owner cancels before event starts
        cancel_resp = client.post(
            f"/api/bookings/{booking_id}/cancel",
            headers=cust_a_headers,
        )
        assert cancel_resp.status_code == 200
        assert cancel_resp.json()["status"] == BookingStatus.CANCELLED.value
        assert future_event.available_seats == 10

        # Double cancellation rejected and seats do not change again
        dup_cancel = client.post(
            f"/api/bookings/{booking_id}/cancel",
            headers=cust_a_headers,
        )
        assert dup_cancel.status_code == 409
        assert future_event.available_seats == 10

        # Missing booking returns 404
        assert (
            client.post(
                f"/api/bookings/{uuid.uuid4()}/cancel",
                headers=cust_a_headers,
            ).status_code
            == 404
        )


@pytest.mark.unit
def test_cannot_cancel_booking_after_event_started() -> None:
    """Cancellation is rejected with 400 once the event start time has passed."""
    for client, event_repo, booking_repo, tokens in _setup_booking_clients():
        event = event_repo.create(
            event_code="STARTED-1",
            name="Already Started",
            venue="Hall",
            category=EventCategory.CONCERT,
            event_datetime=datetime.now(UTC) + timedelta(hours=1),
            ticket_price=Decimal("250.00"),
            available_seats=10,
        )
        cust_headers = {"Authorization": f"Bearer {tokens['cust_a']}"}
        book_resp = client.post(
            f"/api/events/{event.id}/book",
            json={"tickets": 2},
            headers=cust_headers,
        )
        booking_id = book_resp.json()["id"]

        # Advance past event start time
        event.event_datetime = datetime.now(UTC) - timedelta(minutes=1)
        cancel_resp = client.post(
            f"/api/bookings/{booking_id}/cancel",
            headers=cust_headers,
        )
        assert cancel_resp.status_code == 400
        assert event.available_seats == 8
        saved_booking = booking_repo.get_booking_by_id(uuid.UUID(booking_id))
        assert saved_booking is not None
        assert saved_booking.status == BookingStatus.CONFIRMED
