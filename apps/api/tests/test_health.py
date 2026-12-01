"""Smoke tests for API health endpoint."""

from fastapi.testclient import TestClient

from mool_api.main import app


def test_health_check() -> None:
    """Verify /v1/health returns 200 OK."""
    client = TestClient(app)
    response = client.get("/v1/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["service"] == "mool-api"
