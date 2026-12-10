"""Unit tests for the User ORM model and email normalization."""

from datetime import UTC, datetime

import pytest
from sqlalchemy import DateTime

from app.models.user import User, UserRole, normalize_email


@pytest.mark.unit
def test_user_role_enum_values() -> None:
    """UserRole supports only CUSTOMER and ADMIN roles."""
    assert UserRole.CUSTOMER.value == "CUSTOMER"
    assert UserRole.ADMIN.value == "ADMIN"
    assert [role.value for role in UserRole] == ["CUSTOMER", "ADMIN"]


@pytest.mark.unit
def test_normalize_email_strips_and_lowercases() -> None:
    """Email normalization trims whitespace and converts to lowercase."""
    assert normalize_email("  Customer.Name@Example.COM  ") == "customer.name@example.com"


@pytest.mark.unit
def test_user_model_defaults_and_constraints() -> None:
    """User model enforces unique email, non-null columns, CUSTOMER default, and UTC timestamps."""
    user = User(
        name="Test Customer",
        email=normalize_email("Customer@Example.COM"),
        password_hash="$argon2id$v=19$m=65536,t=3,p=4$dummyhash",
    )

    assert user.role == UserRole.CUSTOMER

    table = User.__table__
    assert table.name == "users"
    assert table.c.id.primary_key is True
    assert table.c.email.nullable is False
    assert table.c.email.unique is True
    assert table.c.name.nullable is False
    assert table.c.password_hash.nullable is False
    assert table.c.role.nullable is False
    assert isinstance(table.c.created_at.type, DateTime)
    assert table.c.created_at.type.timezone is True
    assert isinstance(table.c.updated_at.type, DateTime)
    assert table.c.updated_at.type.timezone is True

    # Ensure timestamp defaults produce timezone-aware UTC datetimes
    default_created = table.c.created_at.default.arg(None)
    assert isinstance(default_created, datetime)
    assert default_created.tzinfo == UTC
