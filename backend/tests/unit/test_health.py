"""Unit tests for the health-check endpoint."""

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.mark.unit
def test_health_check_returns_ok_status() -> None:
    """GET /health returns 200 OK with minimal non-sensitive status payload."""
    app = create_app()
    client = TestClient(app)

    response = client.get("/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload == {"status": "ok"}
    assert "database" not in payload
    assert "secret" not in payload


@pytest.mark.unit
def test_openapi_and_swagger_docs_are_available() -> None:
    """Swagger UI and OpenAPI JSON expose documented Day 1 routes."""
    app = create_app()
    client = TestClient(app)

    docs_resp = client.get("/docs")
    openapi_resp = client.get("/openapi.json")

    assert docs_resp.status_code == 200
    assert openapi_resp.status_code == 200
    paths = openapi_resp.json()["paths"]
    assert "/health" in paths
    assert "/api/auth/register" in paths
    assert "/api/auth/login" in paths
    assert "/api/auth/me" in paths
    assert "/api/events" in paths
    assert "/api/events/search" in paths
    assert "/api/events/{event_id}" in paths
    assert "/api/events/{event_id}/book" in paths
    assert "/api/events/{event_id}/add-seats" in paths
    assert "/api/bookings/me" in paths
    assert "/api/bookings/{booking_id}/cancel" in paths


@pytest.mark.unit
def test_cors_preflight_allows_configured_origin_and_blocks_unknown() -> None:
    """CORS preflight OPTIONS succeeds for configured origin and rejects unknown origins."""
    app = create_app()
    client = TestClient(app)

    ok_preflight = client.options(
        "/api/auth/register",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )
    assert ok_preflight.status_code == 200
    assert ok_preflight.headers.get("access-control-allow-origin") == "http://localhost:5173"

    blocked_preflight = client.options(
        "/api/auth/register",
        headers={
            "Origin": "http://evil.example.com",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert blocked_preflight.status_code == 400
