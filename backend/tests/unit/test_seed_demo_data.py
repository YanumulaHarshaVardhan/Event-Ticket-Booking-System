"""Unit tests for the idempotent demo data seeding script."""

from datetime import UTC, datetime

import pytest

from scripts.seed_demo_data import build_demo_events, seed_demo_events
from tests.unit.test_events_api import FakeEventRepository


@pytest.mark.unit
def test_seed_demo_events_covers_all_categories_and_is_idempotent() -> None:
    """Seeding inserts all 4 categories with future dates and skips duplicates on rerun."""
    repo = FakeEventRepository()
    ref = datetime(2027, 1, 1, 12, 0, tzinfo=UTC)

    specs = build_demo_events(reference_time=ref)
    assert len(specs) == 4
    assert {item["category"].value for item in specs} == {
        "concert",
        "conference",
        "sports",
        "theatre",
    }
    assert any(item["available_seats"] == 0 for item in specs)
    assert any(0 < item["available_seats"] <= 10 for item in specs)

    first_count = seed_demo_events(repo, reference_time=ref)
    second_count = seed_demo_events(repo, reference_time=ref)

    assert first_count == 4
    assert second_count == 0
    assert len(repo.list_upcoming(now=ref)) == 4
