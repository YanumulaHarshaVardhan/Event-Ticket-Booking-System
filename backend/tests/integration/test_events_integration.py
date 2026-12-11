"""PostgreSQL integration tests for Day 2 event management and search."""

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
from app.models.user import UserRole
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
def test_event_crud_search_and_concurrent_unique_code_postgres(
    pg_session_factory: sessionmaker[Session],
    db_session: Session,
) -> None:
    """Verify event CRUD, ILIKE search, and concurrent unique event_code against PostgreSQL."""
    user_repo = UserRepository(db_session)
    admin = user_repo.create(
        name="PG Event Admin",
        email="event.admin@example.com",
        password_hash=hash_password("AdminPass123!"),
        role=UserRole.ADMIN,
    )
    token = create_access_token(str(admin.id), "ADMIN", get_settings())
    headers = {"Authorization": f"Bearer {token}"}
    future = (datetime.now(UTC) + timedelta(days=15)).isoformat()

    for client in _make_pg_client(pg_session_factory):
        payload = {
            "event_code": "PG-EVT-001",
            "name": "Bengaluru Jazz Night",
            "venue": "Indiranagar Club",
            "category": "concert",
            "event_datetime": future,
            "ticket_price": "1250.00",
            "available_seats": 100,
        }
        with ThreadPoolExecutor(max_workers=2) as pool:
            f1 = pool.submit(client.post, "/api/events", json=payload, headers=headers)
            f2 = pool.submit(client.post, "/api/events", json=payload, headers=headers)
            results = [f1.result(), f2.result()]

        assert sorted(r.status_code for r in results) == [201, 409]
        created = next(r.json() for r in results if r.status_code == 201)

        search_resp = client.get("/api/events/search?name=jazz&min_price=1000", headers=headers)
        assert search_resp.status_code == 200
        assert len(search_resp.json()) == 1

        update_resp = client.put(
            f"/api/events/{created['id']}",
            json={**payload, "ticket_price": "1400.00", "name": "Updated Jazz Night"},
            headers=headers,
        )
        assert update_resp.status_code == 200
        assert Decimal(str(update_resp.json()["ticket_price"])) == Decimal("1400.00")

        del_resp = client.delete(f"/api/events/{created['id']}", headers=headers)
        assert del_resp.status_code == 200
        assert client.get("/api/events", headers=headers).json() == []
