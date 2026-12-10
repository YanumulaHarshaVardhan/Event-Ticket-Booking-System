"""Business logic for user registration and authentication."""

from sqlalchemy.exc import IntegrityError

from app.core.config import Settings, get_settings
from app.core.exceptions import AuthenticationError, ConflictError
from app.core.logging import get_logger
from app.core.security import create_access_token, hash_password, verify_password
from app.models.user import User, UserRole, normalize_email
from app.repositories.user_repository import UserRepository
from app.schemas.auth import LoginRequest, RegisterRequest

logger = get_logger("auth_service")


class AuthService:
    """Coordinates user registration and authentication workflows."""

    def __init__(
        self,
        user_repository: UserRepository,
        settings: Settings | None = None,
    ) -> None:
        self._users = user_repository
        self._settings = settings or get_settings()

    def register_customer(self, payload: RegisterRequest) -> User:
        """Register a new customer account with Argon2 password hashing."""
        normalized_email = normalize_email(str(payload.email))
        if self._users.get_by_email(normalized_email) is not None:
            raise ConflictError("Email is already registered")

        password_hash = hash_password(payload.password)
        try:
            user = self._users.create(
                name=payload.name,
                email=normalized_email,
                password_hash=password_hash,
                role=UserRole.CUSTOMER,
            )
        except IntegrityError as exc:
            raise ConflictError("Email is already registered") from exc

        logger.info(
            "Registered customer user_id=%s role=%s",
            user.id,
            user.role.value,
            extra={"event": "auth.register"},
        )
        return user

    def authenticate_user(self, payload: LoginRequest) -> str:
        """Validate credentials and return a signed JWT access token."""
        normalized_email = normalize_email(str(payload.email))
        user = self._users.get_by_email(normalized_email)
        if user is None or not verify_password(payload.password, user.password_hash):
            logger.warning("Failed login attempt", extra={"event": "auth.login_failed"})
            raise AuthenticationError("Invalid email or password")

        token = create_access_token(
            subject=str(user.id),
            role=user.role.value,
            settings=self._settings,
        )
        logger.info(
            "Authenticated user_id=%s role=%s",
            user.id,
            user.role.value,
            extra={"event": "auth.login"},
        )
        return token
