"""Repository for User database persistence operations."""

import uuid

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.user import User, UserRole, normalize_email


class UserRepository:
    """Data-access layer for User entities."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def get_by_email(self, email: str) -> User | None:
        """Fetch a user by normalized email address."""
        normalized = normalize_email(email)
        stmt = select(User).where(User.email == normalized)
        return self._db.scalar(stmt)

    def get_by_id(self, user_id: uuid.UUID) -> User | None:
        """Fetch a user by primary key UUID."""
        stmt = select(User).where(User.id == user_id)
        return self._db.scalar(stmt)

    def create(self, *, name: str, email: str, password_hash: str, role: UserRole) -> User:
        """Persist a new user and roll back if a uniqueness constraint is violated."""
        user = User(
            name=name,
            email=normalize_email(email),
            password_hash=password_hash,
            role=role,
        )
        self._db.add(user)
        try:
            self._db.commit()
        except IntegrityError:
            self._db.rollback()
            raise
        self._db.refresh(user)
        return user
