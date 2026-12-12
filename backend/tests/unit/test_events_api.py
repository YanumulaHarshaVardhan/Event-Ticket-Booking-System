"""Unit and API tests for event creation (POST /api/events) and listing (GET /api/events)."""

import uuid
from collections.abc import Generator
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import IntegrityError

from app.core.config import get_settings
from app.core.security import create_access_token, hash_password
from app.dependencies.auth import get_user_repository
from app.main import create_app
from app.models.event import Event, EventCategory, normalize_event_code
from app.models.user import UserRole
from app.repositories.event_repository import EventRepository
from app.routers.events import get_event_service
from app.services.event_service import EventService
from tests.unit.test_auth_register import FakeUserRepository


class FakeEventRepository(EventRepository):
    """In-memory repository double for fast unit tests of EventService and event routes."""

    def __init__(self, raise_integrity_on_save: bool = False) -> None:
        self._events: dict[uuid.UUID, Event] = {}
        self._events_with_bookings: set[uuid.UUID] = set()
        self._raise_integrity_on_save = raise_integrity_on_save

    def get_by_id(self, event_id: uuid.UUID, *, include_deleted: bool = False) -> Event | None:
        event = self._events.get(event_id)
        if event is None or (not include_deleted and event.is_deleted):
            return None
        return event

    def get_by_event_code(self, event_code: str) -> Event | None:
        target = normalize_event_code(event_code).lower()
        for event in self._events.values():
            if event.event_code.lower() == target:
                return event
        return None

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
        if self._raise_integrity_on_save:
            raise IntegrityError("INSERT", {}, Exception("duplicate event_code"))
        if self.get_by_event_code(event_code) is not None:
            raise IntegrityError("INSERT", {}, Exception("duplicate event_code"))
        event = Event(
            id=uuid.uuid4(),
            event_code=normalize_event_code(event_code),
            name=name,
            venue=venue,
            category=category,
            event_datetime=event_datetime,
            ticket_price=ticket_price,
            available_seats=available_seats,
        )
        self._events[event.id] = event
        return event

    def list_upcoming(self, *, now: datetime) -> list[Event]:
        return sorted(
            [e for e in self._events.values() if not e.is_deleted and e.event_datetime >= now],
            key=lambda e: e.event_datetime,
        )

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
        results = self.list_upcoming(now=now)
        if name:
            needle = name.strip().lower()
            results = [e for e in results if needle in e.name.lower()]
        if venue:
            needle = venue.strip().lower()
            results = [e for e in results if needle in e.venue.lower()]
        if categories:
            allowed = set(categories)
            results = [e for e in results if e.category in allowed]
        elif category is not None:
            results = [e for e in results if e.category == category]
        if start_date is not None:
            results = [e for e in results if e.event_datetime >= start_date]
        if end_date is not None:
            results = [e for e in results if e.event_datetime <= end_date]
        if min_price is not None:
            results = [e for e in results if e.ticket_price >= min_price]
        if max_price is not None:
            results = [e for e in results if e.ticket_price <= max_price]
        return results

    def update(self, event: Event) -> Event:
        if self._raise_integrity_on_save:
            raise IntegrityError("UPDATE", {}, Exception("duplicate event_code"))
        existing = self.get_by_event_code(event.event_code)
        if existing is not None and existing.id != event.id:
            raise IntegrityError("UPDATE", {}, Exception("duplicate event_code"))
        self._events[event.id] = event
        return event

    def has_bookings(self, event_id: uuid.UUID) -> bool:
        return event_id in self._events_with_bookings

    def soft_delete(self, event: Event, *, deleted_at: datetime) -> Event:
        event.is_deleted = True
        event.deleted_at = deleted_at
        return event

    def hard_delete(self, event: Event) -> None:
        self._events.pop(event.id, None)


def _setup_client(
    event_repo: FakeEventRepository,
) -> Generator[tuple[TestClient, str, str], None, None]:
    user_repo = FakeUserRepository()
    admin = user_repo.create(
        name="Admin",
        email="admin@example.com",
        password_hash=hash_password("AdminPass123!"),
        role=UserRole.ADMIN,
    )
    customer = user_repo.create(
        name="Customer",
        email="customer@example.com",
        password_hash=hash_password("CustPass123!"),
        role=UserRole.CUSTOMER,
    )
    settings = get_settings()
    admin_token = create_access_token(str(admin.id), "ADMIN", settings)
    customer_token = create_access_token(str(customer.id), "CUSTOMER", settings)

    app = create_app()
    app.dependency_overrides[get_user_repository] = lambda: user_repo
    app.dependency_overrides[get_event_service] = lambda: EventService(event_repository=event_repo)
    yield TestClient(app), admin_token, customer_token
    app.dependency_overrides.clear()


def _valid_event_payload(**overrides: object) -> dict:
    future = (datetime.now(UTC) + timedelta(days=30)).isoformat()
    payload: dict = {
        "event_code": "EVT-001",
        "name": "Music Festival",
        "venue": "Bengaluru Convention Centre",
        "category": "concert",
        "event_datetime": future,
        "ticket_price": "999.00",
        "available_seats": 100,
    }
    payload.update(overrides)
    return payload


@pytest.mark.unit
def test_admin_creates_event_successfully() -> None:
    """Admin can create an event and receives 201 Created with normalized Decimal price."""
    repo = FakeEventRepository()
    for client, admin_token, _ in _setup_client(repo):
        resp = client.post(
            "/api/events",
            json=_valid_event_payload(),
            headers={"Authorization": f"Bearer {admin_token}"},
        )

    assert resp.status_code == 201
    data = resp.json()
    assert uuid.UUID(data["id"])
    assert data["event_code"] == "EVT-001"
    assert data["name"] == "Music Festival"
    assert data["venue"] == "Bengaluru Convention Centre"
    assert data["category"] == "concert"
    assert Decimal(str(data["ticket_price"])) == Decimal("999.00")
    assert data["available_seats"] == 100


@pytest.mark.unit
def test_create_event_requires_admin_authorization() -> None:
    """Customer receives 403 and unauthenticated user receives 401 when creating events."""
    repo = FakeEventRepository()
    for client, _, customer_token in _setup_client(repo):
        unauth = client.post("/api/events", json=_valid_event_payload())
        forbidden = client.post(
            "/api/events",
            json=_valid_event_payload(),
            headers={"Authorization": f"Bearer {customer_token}"},
        )

    assert unauth.status_code == 401
    assert forbidden.status_code == 403


@pytest.mark.unit
def test_create_event_rejects_duplicate_and_concurrent_event_code() -> None:
    """Duplicate, case-insensitive duplicate, and concurrent event_code return 409."""
    repo = FakeEventRepository()
    for client, admin_token, _ in _setup_client(repo):
        first = client.post(
            "/api/events",
            json=_valid_event_payload(event_code="EVT-001"),
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert first.status_code == 201

        dup = client.post(
            "/api/events",
            json=_valid_event_payload(event_code="evt-001"),
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert dup.status_code == 409

    race_repo = FakeEventRepository(raise_integrity_on_save=True)
    for client, admin_token, _ in _setup_client(race_repo):
        race_resp = client.post(
            "/api/events",
            json=_valid_event_payload(event_code="EVT-RACE"),
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert race_resp.status_code == 409


@pytest.mark.unit
@pytest.mark.parametrize(
    "bad_override",
    [
        {"event_code": "   "},
        {"name": ""},
        {"venue": "   "},
        {"category": "hackathon"},
        {"event_datetime": "not-a-date"},
        {"event_datetime": "2027-06-20T18:00:00"},
        {"ticket_price": -1},
        {"ticket_price": "12.345"},
        {"available_seats": -5},
        {"available_seats": 10.5},
        {"available_seats": True},
    ],
)
def test_create_event_rejects_invalid_inputs_with_422(bad_override: dict) -> None:
    """Invalid fields, categories, naive dates, negative prices, and non-int seats return 422."""
    repo = FakeEventRepository()
    for client, admin_token, _ in _setup_client(repo):
        resp = client.post(
            "/api/events",
            json=_valid_event_payload(**bad_override),
            headers={"Authorization": f"Bearer {admin_token}"},
        )

    assert resp.status_code == 422


@pytest.mark.unit
def test_list_upcoming_events_sorted_includes_sold_out_and_excludes_past_and_deleted() -> None:
    """GET /api/events returns upcoming events sorted by datetime, including sold-out."""
    repo = FakeEventRepository()
    now = datetime.now(UTC)
    past = repo.create(
        event_code="PAST-1",
        name="Past Concert",
        venue="Old Hall",
        category=EventCategory.CONCERT,
        event_datetime=now - timedelta(days=1),
        ticket_price=Decimal("500.00"),
        available_seats=20,
    )
    later = repo.create(
        event_code="UP-2",
        name="Tech Conf",
        venue="Hub",
        category=EventCategory.CONFERENCE,
        event_datetime=now + timedelta(days=10),
        ticket_price=Decimal("1500.00"),
        available_seats=0,
    )
    sooner = repo.create(
        event_code="UP-1",
        name="City Derby",
        venue="Stadium",
        category=EventCategory.SPORTS,
        event_datetime=now + timedelta(days=2),
        ticket_price=Decimal("750.00"),
        available_seats=50,
    )
    deleted = repo.create(
        event_code="DEL-1",
        name="Cancelled Show",
        venue="Theatre",
        category=EventCategory.THEATRE,
        event_datetime=now + timedelta(days=5),
        ticket_price=Decimal("400.00"),
        available_seats=10,
    )
    repo.soft_delete(deleted, deleted_at=now)

    for client, _, customer_token in _setup_client(repo):
        unauth = client.get("/api/events")
        assert unauth.status_code == 401

        resp = client.get("/api/events", headers={"Authorization": f"Bearer {customer_token}"})

    assert resp.status_code == 200
    items = resp.json()
    codes = [item["event_code"] for item in items]
    assert codes == [sooner.event_code, later.event_code]
    assert past.event_code not in codes
    assert deleted.event_code not in codes
    assert items[1]["available_seats"] == 0


@pytest.mark.unit
def test_list_upcoming_events_returns_empty_list_when_none_exist() -> None:
    """GET /api/events returns [] when no upcoming events exist."""
    repo = FakeEventRepository()
    for client, _, customer_token in _setup_client(repo):
        resp = client.get("/api/events", headers={"Authorization": f"Bearer {customer_token}"})

    assert resp.status_code == 200
    assert resp.json() == []
