"""PostgreSQL concurrency and transactional integration tests for Day 3 bookings."""

from collections.abc import Generator
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.core.security import create_access_token, hash_password
from app.db.session import get_db
from app.main import create_app
from app.models.event import Event, EventCategory
from app.models.user import UserRole
from app.repositories.event_repository import EventRepository
from app.repositories.user_repository import UserRepository


def _make_pg_client(
    pg_session_factory: sessionmaker[Session],
) -> Generator[TestClient, None, None]:
    app = create_app()

    def override_get_db() -> Generator[Session, None, None]:
        session = pg_session_factory()
        try:
            yield session
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.mark.integration
def test_concurrent_bookings_prevent_overselling_with_postgres_row_locks(
    pg_session_factory: sessionmaker[Session],
    db_session: Session,
) -> None:
    """Two simultaneous 4-seat requests on a 5-seat event yield one 201 and one 409."""
    user_repo = UserRepository(db_session)
    cust_a = user_repo.create(
        name="Cust A",
        email="race.a@example.com",
        password_hash=hash_password("Pass12345!"),
        role=UserRole.CUSTOMER,
    )
    cust_b = user_repo.create(
        name="Cust B",
        email="race.b@example.com",
        password_hash=hash_password("Pass12345!"),
        role=UserRole.CUSTOMER,
    )
    event_repo = EventRepository(db_session)
    event = event_repo.create(
        event_code="RACE-5",
        name="Hot Concert",
        venue="Main Arena",
        category=EventCategory.CONCERT,
        event_datetime=datetime.now(UTC) + timedelta(days=20),
        ticket_price=Decimal("500.00"),
        available_seats=5,
    )
    settings = get_settings()
    token_a = create_access_token(str(cust_a.id), "CUSTOMER", settings)
    token_b = create_access_token(str(cust_b.id), "CUSTOMER", settings)

    for client in _make_pg_client(pg_session_factory):
        with ThreadPoolExecutor(max_workers=2) as pool:
            f1 = pool.submit(
                client.post,
                f"/api/events/{event.id}/book",
                json={"tickets": 4},
                headers={"Authorization": f"Bearer {token_a}"},
            )
            f2 = pool.submit(
                client.post,
                f"/api/events/{event.id}/book",
                json={"tickets": 4},
                headers={"Authorization": f"Bearer {token_b}"},
            )
            statuses = sorted([f1.result().status_code, f2.result().status_code])

    assert statuses == [201, 409]
    db_session.expire_all()
    refreshed = db_session.get(Event, event.id)
    assert refreshed is not None
    assert refreshed.available_seats == 1


@pytest.mark.integration
def test_concurrent_cancellations_restore_seats_only_once(
    pg_session_factory: sessionmaker[Session],
    db_session: Session,
) -> None:
    """Simultaneous cancellation attempts succeed once (200) and fail once (409)."""
    user_repo = UserRepository(db_session)
    cust = user_repo.create(
        name="Cancel Race User",
        email="cancel.race@example.com",
        password_hash=hash_password("Pass12345!"),
        role=UserRole.CUSTOMER,
    )
    event_repo = EventRepository(db_session)
    event = event_repo.create(
        event_code="CANC-RACE",
        name="Expo",
        venue="Center",
        category=EventCategory.CONFERENCE,
        event_datetime=datetime.now(UTC) + timedelta(days=10),
        ticket_price=Decimal("250.00"),
        available_seats=10,
    )
    token = create_access_token(str(cust.id), "CUSTOMER", get_settings())
    headers = {"Authorization": f"Bearer {token}"}

    for client in _make_pg_client(pg_session_factory):
        book_resp = client.post(
            f"/api/events/{event.id}/book",
            json={"tickets": 3},
            headers=headers,
        )
        assert book_resp.status_code == 201
        booking_id = book_resp.json()["id"]

        with ThreadPoolExecutor(max_workers=2) as pool:
            f1 = pool.submit(client.post, f"/api/bookings/{booking_id}/cancel", headers=headers)
            f2 = pool.submit(client.post, f"/api/bookings/{booking_id}/cancel", headers=headers)
            statuses = sorted([f1.result().status_code, f2.result().status_code])

    assert statuses == [200, 409]
    db_session.expire_all()
    refreshed = db_session.get(Event, event.id)
    assert refreshed is not None
    assert refreshed.available_seats == 10
