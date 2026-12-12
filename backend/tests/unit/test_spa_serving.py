"""Unit tests for combined single-URL React SPA static asset and fallback serving."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.mark.unit
def test_spa_routes_and_assets_served_when_dist_exists(tmp_path: Path) -> None:
    """FastAPI serves built React index.html for SPA routes without shadowing API routes."""
    assets_dir = tmp_path / "assets"
    assets_dir.mkdir()
    (assets_dir / "app.js").write_text("console.log('eventora');", encoding="utf-8")
    (tmp_path / "index.html").write_text(
        "<!doctype html><html><body><div id='root'>Eventora</div></body></html>",
        encoding="utf-8",
    )

    app = create_app(frontend_dist_dir=tmp_path)
    client = TestClient(app)

    root_resp = client.get("/")
    assert root_resp.status_code == 200
    assert "Eventora" in root_resp.text

    spa_resp = client.get("/events/upcoming")
    assert spa_resp.status_code == 200
    assert "Eventora" in spa_resp.text

    asset_resp = client.get("/assets/app.js")
    assert asset_resp.status_code == 200
    assert "console.log('eventora')" in asset_resp.text

    health_resp = client.get("/health")
    assert health_resp.status_code == 200
    assert health_resp.json() == {"status": "ok"}

    unknown_api = client.get("/api/does-not-exist")
    assert unknown_api.status_code == 404
    assert unknown_api.json() == {"detail": "Not Found"}

    docs_resp = client.get("/docs")
    assert docs_resp.status_code == 200
