"""Idempotent demo event seeding script using relative future dates."""

import sys
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path

_BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

from app.db.session import get_session_factory  # noqa: E402
from app.models.event import EventCategory  # noqa: E402
from app.repositories.event_repository import EventRepository  # noqa: E402


def build_demo_events(reference_time: datetime | None = None) -> list[dict]:
    """Generate deterministic demo events relative to the current UTC time."""
    now = reference_time or datetime.now(UTC)
    return [
        {
            "event_code": "DEMO-CONCERT-01",
            "name": "Bengaluru Indie Music Night",
            "venue": "Indiranagar Amphitheatre, Bengaluru",
            "category": EventCategory.CONCERT,
            "event_datetime": now + timedelta(days=7, hours=2),
            "ticket_price": Decimal("999.00"),
            "available_seats": 120,
        },
        {
            "event_code": "DEMO-CONF-01",
            "name": "Cloud & AI Engineering Summit",
            "venue": "Hyderabad International Convention Centre",
            "category": EventCategory.CONFERENCE,
            "event_datetime": now + timedelta(days=14, hours=4),
            "ticket_price": Decimal("2499.00"),
            "available_seats": 6,
        },
        {
            "event_code": "DEMO-SPORTS-01",
            "name": "Premier T20 Floodlight Clash",
            "venue": "M. Chinnaswamy Stadium, Bengaluru",
            "category": EventCategory.SPORTS,
            "event_datetime": now + timedelta(days=21, hours=3),
            "ticket_price": Decimal("1499.00"),
            "available_seats": 0,
        },
        {
            "event_code": "DEMO-THEATRE-01",
            "name": "Classical Stage Symphony",
            "venue": "Ranga Shankara Theatre, Bengaluru",
            "category": EventCategory.THEATRE,
            "event_datetime": now + timedelta(days=28, hours=1),
            "ticket_price": Decimal("650.00"),
            "available_seats": 45,
        },
    ]


def seed_demo_events(repo: EventRepository, reference_time: datetime | None = None) -> int:
    """Insert missing demo events without duplicating existing event codes."""
    inserted = 0
    for item in build_demo_events(reference_time=reference_time):
        if repo.get_by_event_code(item["event_code"]) is not None:
            continue
        repo.create(**item)
        inserted += 1
    return inserted


def main() -> int:
    """CLI entrypoint for seeding fictional demo events."""
    session_factory = get_session_factory()
    db = session_factory()
    try:
        count = seed_demo_events(EventRepository(db))
        print(f"Seeded {count} demo event(s).")
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
