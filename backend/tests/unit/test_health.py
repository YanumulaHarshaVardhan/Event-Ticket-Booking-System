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
