"""Secure CLI utility for provisioning an ADMIN account."""

import argparse
import getpass
import sys
from collections.abc import Sequence
from pathlib import Path

from pydantic import EmailStr, TypeAdapter, ValidationError
from sqlalchemy.exc import IntegrityError

# Allow running directly as `python scripts/create_admin.py` from backend/
_BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

from app.core.exceptions import ConflictError  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.db.session import get_session_factory  # noqa: E402
from app.models.user import User, UserRole, normalize_email  # noqa: E402
from app.repositories.user_repository import UserRepository  # noqa: E402
from app.schemas.auth import MAX_PASSWORD_LENGTH, MIN_PASSWORD_LENGTH  # noqa: E402

_email_adapter = TypeAdapter(EmailStr)


def _validate_admin_input(name: str, email: str, password: str) -> tuple[str, str]:
    cleaned_name = name.strip()
    if not cleaned_name or len(cleaned_name) > 120:
        raise ValueError("Admin name must be between 1 and 120 non-whitespace characters.")

    normalized_email = normalize_email(email)
    try:
        _email_adapter.validate_python(normalized_email)
    except ValidationError as exc:
        raise ValueError("Invalid email address.") from exc

    if len(password) < MIN_PASSWORD_LENGTH or len(password) > MAX_PASSWORD_LENGTH:
        raise ValueError(
            f"Password must be between {MIN_PASSWORD_LENGTH} and {MAX_PASSWORD_LENGTH} characters."
        )

    return cleaned_name, normalized_email


def create_admin_user(
    *,
    repo: UserRepository,
    name: str,
    email: str,
    password: str,
) -> User:
    """Validate input, hash password, and create an ADMIN without promoting existing users."""
    cleaned_name, normalized_email = _validate_admin_input(name, email, password)

    if repo.get_by_email(normalized_email) is not None:
        raise ConflictError("Email is already registered")

    password_hash = hash_password(password)
    try:
        return repo.create(
            name=cleaned_name,
            email=normalized_email,
            password_hash=password_hash,
            role=UserRole.ADMIN,
        )
    except IntegrityError as exc:
        raise ConflictError("Email is already registered") from exc


def main(
    argv: Sequence[str] | None = None,
    repo_override: UserRepository | None = None,
) -> int:
    """CLI entrypoint for interactive admin provisioning."""
    parser = argparse.ArgumentParser(description="Create an administrator account.")
    parser.add_argument("--name", help="Administrator display name")
    parser.add_argument("--email", help="Administrator email address")
    args = parser.parse_args(list(argv) if argv is not None else None)

    name = args.name if args.name is not None else input("Admin name: ")
    email = args.email if args.email is not None else input("Admin email: ")

    password = getpass.getpass("Admin password: ")
    confirm_password = getpass.getpass("Confirm admin password: ")
    if password != confirm_password:
        print("Error: Passwords do not match.", file=sys.stderr)
        return 1

    if repo_override is not None:
        try:
            admin = create_admin_user(
                repo=repo_override,
                name=name,
                email=email,
                password=password,
            )
            print(f"Created admin account: {admin.email} (id={admin.id})")
            return 0
        except (ValueError, ConflictError) as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1

    session_factory = get_session_factory()
    db = session_factory()
    try:
        repo = UserRepository(db)
        admin = create_admin_user(repo=repo, name=name, email=email, password=password)
        print(f"Created admin account: {admin.email} (id={admin.id})")
        return 0
    except (ValueError, ConflictError) as exc:
        db.rollback()
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
