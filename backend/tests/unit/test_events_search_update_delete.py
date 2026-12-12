"""Unit and API tests for event search, update, and deletion endpoints."""

import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from app.models.event import EventCategory
from tests.unit.test_events_api import FakeEventRepository, _setup_client, _valid_event_payload


@pytest.mark.unit
def test_search_events_filters_and_route_precedence() -> None:
    """GET /api/events/search filters by name, venue, category, date range, and price range."""
    repo = FakeEventRepository()
    now = datetime.now(UTC)

    # Past event should not appear in upcoming search results
    repo.create(
        event_code="PAST-SEARCH",
        name="Rock Concert",
        venue="Bengaluru Arena",
        category=EventCategory.CONCERT,
        event_datetime=now - timedelta(days=2),
        ticket_price=Decimal("500.00"),
        available_seats=50,
    )
    e1 = repo.create(
        event_code="EVT-CONCERT-1",
        name="Indie Rock Night",
        venue="Bengaluru Palace",
        category=EventCategory.CONCERT,
        event_datetime=now + timedelta(days=5),
        ticket_price=Decimal("800.00"),
        available_seats=100,
    )
    e2 = repo.create(
        event_code="EVT-CONF-1",
        name="PyCon Summit",
        venue="Hyderabad Convention Centre",
        category=EventCategory.CONFERENCE,
        event_datetime=now + timedelta(days=15),
        ticket_price=Decimal("2500.00"),
        available_seats=200,
    )

    for client, _, customer_token in _setup_client(repo):
        headers = {"Authorization": f"Bearer {customer_token}"}

        unauth = client.get("/api/events/search")
        assert unauth.status_code == 401

        by_name = client.get("/api/events/search?name=rock", headers=headers)
        assert by_name.status_code == 200
        assert [item["event_code"] for item in by_name.json()] == [e1.event_code]

        by_venue = client.get("/api/events/search?venue=hyderabad", headers=headers)
        assert by_venue.status_code == 200
        assert [item["event_code"] for item in by_venue.json()] == [e2.event_code]

        by_category = client.get("/api/events/search?category=conference", headers=headers)
        assert by_category.status_code == 200
        assert [item["event_code"] for item in by_category.json()] == [e2.event_code]

        by_price = client.get(
            "/api/events/search?min_price=700&max_price=1000",
            headers=headers,
        )
        assert by_price.status_code == 200
        assert [item["event_code"] for item in by_price.json()] == [e1.event_code]

        start = (now + timedelta(days=10)).date().isoformat()
        end = (now + timedelta(days=20)).date().isoformat()
        by_date = client.get(
            f"/api/events/search?start_date={start}&end_date={end}",
            headers=headers,
        )
        assert by_date.status_code == 200
        assert [item["event_code"] for item in by_date.json()] == [e2.event_code]

        empty = client.get("/api/events/search?name=nonexistent", headers=headers)
        assert empty.status_code == 200
        assert empty.json() == []


@pytest.mark.unit
def test_search_events_supports_multiple_categories() -> None:
    """GET /api/events/search accepts comma-separated or repeated category params."""
    repo = FakeEventRepository()
    now = datetime.now(UTC)

    e_concert = repo.create(
        event_code="EVT-M-CONCERT",
        name="Acoustic Night",
        venue="Bengaluru",
        category=EventCategory.CONCERT,
        event_datetime=now + timedelta(days=5),
        ticket_price=Decimal("800.00"),
        available_seats=50,
    )
    e_conf = repo.create(
        event_code="EVT-M-CONF",
        name="Tech Conf",
        venue="Hyderabad",
        category=EventCategory.CONFERENCE,
        event_datetime=now + timedelta(days=6),
        ticket_price=Decimal("1800.00"),
        available_seats=50,
    )
    e_sports = repo.create(
        event_code="EVT-M-SPORTS",
        name="Derby Match",
        venue="Bengaluru",
        category=EventCategory.SPORTS,
        event_datetime=now + timedelta(days=7),
        ticket_price=Decimal("1200.00"),
        available_seats=50,
    )

    for client, _, customer_token in _setup_client(repo):
        headers = {"Authorization": f"Bearer {customer_token}"}

        comma_resp = client.get("/api/events/search?category=concert,sports", headers=headers)
        assert comma_resp.status_code == 200
        assert [item["event_code"] for item in comma_resp.json()] == [
            e_concert.event_code,
            e_sports.event_code,
        ]

        repeated_resp = client.get(
            "/api/events/search?category=concert&category=conference",
            headers=headers,
        )
        assert repeated_resp.status_code == 200
        assert [item["event_code"] for item in repeated_resp.json()] == [
            e_concert.event_code,
            e_conf.event_code,
        ]

        bad_resp = client.get("/api/events/search?category=concert,invalidcat", headers=headers)
        assert bad_resp.status_code == 422


@pytest.mark.unit
def test_search_events_rejects_invalid_ranges() -> None:
    """GET /api/events/search rejects min_price > max_price and start_date > end_date with 422."""
    repo = FakeEventRepository()
    for client, _, customer_token in _setup_client(repo):
        headers = {"Authorization": f"Bearer {customer_token}"}
        bad_price = client.get(
            "/api/events/search?min_price=1000&max_price=500",
            headers=headers,
        )
        bad_date = client.get(
            "/api/events/search?start_date=2027-07-10&end_date=2027-07-01",
            headers=headers,
        )

    assert bad_price.status_code == 422
    assert bad_date.status_code == 422


@pytest.mark.unit
def test_admin_updates_event_and_handles_codes_and_permissions() -> None:
    """PUT /api/events/:id updates details, allows same code, and blocks duplicates/customers."""
    repo = FakeEventRepository()
    now = datetime.now(UTC)
    event1 = repo.create(
        event_code="EVT-101",
        name="Original Name",
        venue="Venue A",
        category=EventCategory.THEATRE,
        event_datetime=now + timedelta(days=10),
        ticket_price=Decimal("450.00"),
        available_seats=60,
    )
    event2 = repo.create(
        event_code="EVT-102",
        name="Second Event",
        venue="Venue B",
        category=EventCategory.SPORTS,
        event_datetime=now + timedelta(days=12),
        ticket_price=Decimal("600.00"),
        available_seats=80,
    )

    for client, admin_token, customer_token in _setup_client(repo):
        admin_headers = {"Authorization": f"Bearer {admin_token}"}
        cust_headers = {"Authorization": f"Bearer {customer_token}"}

        # Retain same code
        update_ok = client.put(
            f"/api/events/{event1.id}",
            json=_valid_event_payload(
                event_code="EVT-101",
                name="Updated Show",
                ticket_price="550.00",
                available_seats=75,
            ),
            headers=admin_headers,
        )
        assert update_ok.status_code == 200
        assert update_ok.json()["name"] == "Updated Show"
        assert Decimal(str(update_ok.json()["ticket_price"])) == Decimal("550.00")

        # Duplicate another event's code -> 409
        dup_code = client.put(
            f"/api/events/{event1.id}",
            json=_valid_event_payload(event_code=event2.event_code),
            headers=admin_headers,
        )
        assert dup_code.status_code == 409

        # Nonexistent event -> 404
        missing = client.put(
            f"/api/events/{uuid.uuid4()}",
            json=_valid_event_payload(event_code="EVT-NEW"),
            headers=admin_headers,
        )
        assert missing.status_code == 404

        # Unauthorized -> 403 / 401
        assert (
            client.put(
                f"/api/events/{event1.id}",
                json=_valid_event_payload(),
                headers=cust_headers,
            ).status_code
            == 403
        )
        assert (
            client.put(
                f"/api/events/{event1.id}",
                json=_valid_event_payload(),
            ).status_code
            == 401
        )


@pytest.mark.unit
def test_admin_deletes_event_preserving_booking_history_policy() -> None:
    """DELETE /api/events/:id removes event from listings and soft-deletes if bookings exist."""
    repo = FakeEventRepository()
    now = datetime.now(UTC)
    unbooked = repo.create(
        event_code="DEL-FREE",
        name="Unbooked Event",
        venue="Hall 1",
        category=EventCategory.CONFERENCE,
        event_datetime=now + timedelta(days=7),
        ticket_price=Decimal("200.00"),
        available_seats=30,
    )
    booked = repo.create(
        event_code="DEL-BOOKED",
        name="Booked Event",
        venue="Hall 2",
        category=EventCategory.CONCERT,
        event_datetime=now + timedelta(days=9),
        ticket_price=Decimal("300.00"),
        available_seats=40,
    )
    repo._events_with_bookings.add(booked.id)

    for client, admin_token, customer_token in _setup_client(repo):
        admin_headers = {"Authorization": f"Bearer {admin_token}"}
        cust_headers = {"Authorization": f"Bearer {customer_token}"}

        assert client.delete(f"/api/events/{unbooked.id}").status_code == 401
        assert client.delete(f"/api/events/{unbooked.id}", headers=cust_headers).status_code == 403

        del_free = client.delete(f"/api/events/{unbooked.id}", headers=admin_headers)
        assert del_free.status_code == 200
        assert repo.get_by_id(unbooked.id, include_deleted=True) is None

        del_booked = client.delete(f"/api/events/{booked.id}", headers=admin_headers)
        assert del_booked.status_code == 200
        preserved = repo.get_by_id(booked.id, include_deleted=True)
        assert preserved is not None
        assert preserved.is_deleted is True

        # Deleting again returns 404
        assert client.delete(f"/api/events/{booked.id}", headers=admin_headers).status_code == 404

        # Neither deleted event appears in upcoming list or search
        listed = client.get("/api/events", headers=cust_headers).json()
        assert listed == []
        searched = client.get("/api/events/search", headers=cust_headers).json()
        assert searched == []
