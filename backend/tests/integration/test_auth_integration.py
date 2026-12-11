"""PostgreSQL integration tests for Day 1 authentication, authorization, and constraints."""

from collections.abc import Generator
from concurrent.futures import ThreadPoolExecutor
from typing import Annotated

import pytest
from fastapi import Depends
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.core.exceptions import ConflictError
from app.core.security import verify_password
from app.db.session import get_db
from app.dependencies.auth import get_current_user, require_admin
from app.main import create_app
from app.models.user import User, UserRole
from app.repositories.user_repository import UserRepository
from scripts.create_admin import create_admin_user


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

    @app.get("/_test/protected")
    def protected_route(current_user: Annotated[User, Depends(get_current_user)]) -> dict:
        return {"id": str(current_user.id), "role": current_user.role.value}

    @app.get("/_test/admin")
    def admin_route(admin_user: Annotated[User, Depends(require_admin)]) -> dict:
        return {"id": str(admin_user.id), "role": admin_user.role.value}

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.mark.integration
def test_postgres_enforces_unique_email_constraint(db_session: Session) -> None:
    """PostgreSQL rejects duplicate email addresses at the database constraint level."""
    repo = UserRepository(db_session)
    repo.create(
        name="User One",
        email="unique@example.com",
        password_hash="$argon2id$v=19$m=65536,t=3,p=4$dummy",
        role=UserRole.CUSTOMER,
    )

    with pytest.raises(IntegrityError):
        repo.create(
            name="User Two",
            email="unique@example.com",
            password_hash="$argon2id$v=19$m=65536,t=3,p=4$dummy",
            role=UserRole.CUSTOMER,
        )


@pytest.mark.integration
def test_postgres_test_isolation_starts_clean(db_session: Session) -> None:
    """Each integration test begins with an empty users table."""
    count = len(db_session.scalars(select(User)).all())
    assert count == 0


@pytest.mark.integration
def test_register_login_and_rbac_end_to_end(
    pg_session_factory: sessionmaker[Session],
    db_session: Session,
) -> None:
    """Full auth flow works end-to-end against PostgreSQL, including DB role authority."""
    for client in _make_pg_client(pg_session_factory):
        reg = client.post(
            "/api/auth/register",
            json={
                "name": "PG Customer",
                "email": "PG.Customer@Example.COM",
                "password": "StrongPassword123!",
            },
        )
        assert reg.status_code == 201
        user_id = reg.json()["id"]

        login = client.post(
            "/api/auth/login",
            json={"email": "pg.customer@example.com", "password": "StrongPassword123!"},
        )
        assert login.status_code == 200
        token = login.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        assert client.get("/_test/protected", headers=headers).status_code == 200
        assert client.get("/_test/admin", headers=headers).status_code == 403

        # Promote user in DB; existing token reflects authoritative DB role immediately
        user = db_session.scalar(select(User).where(User.email == "pg.customer@example.com"))
        assert user is not None
        assert str(user.id) == user_id
        assert verify_password("StrongPassword123!", user.password_hash) is True
        user.role = UserRole.ADMIN
        db_session.commit()

        admin_resp = client.get("/_test/admin", headers=headers)
        assert admin_resp.status_code == 200
        assert admin_resp.json()["role"] == "ADMIN"


@pytest.mark.integration
def test_concurrent_duplicate_registration_against_postgres(
    pg_session_factory: sessionmaker[Session],
) -> None:
    """Simultaneous registrations with the same email produce exactly one 201 and one 409."""
    payload = {
        "name": "Concurrent Customer",
        "email": "concurrent@example.com",
        "password": "StrongPassword123!",
    }

    for client in _make_pg_client(pg_session_factory):
        with ThreadPoolExecutor(max_workers=2) as pool:
            f1 = pool.submit(client.post, "/api/auth/register", json=payload)
            f2 = pool.submit(client.post, "/api/auth/register", json=payload)
            statuses = sorted([f1.result().status_code, f2.result().status_code])

    assert statuses == [201, 409]


@pytest.mark.integration
def test_create_admin_script_against_postgres(db_session: Session) -> None:
    """create_admin_user persists ADMIN in PostgreSQL and refuses duplicate emails."""
    repo = UserRepository(db_session)
    admin = create_admin_user(
        repo=repo,
        name="PG Admin",
        email="pgadmin@example.com",
        password="AdminStrongPassword123!",
    )
    assert admin.role == UserRole.ADMIN

    with pytest.raises(ConflictError):
        create_admin_user(
            repo=repo,
            name="PG Admin Dup",
            email="pgadmin@example.com",
            password="AdminStrongPassword123!",
        )
