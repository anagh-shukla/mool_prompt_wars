"""Comprehensive tests for M4 API, auth, CSRF, RLS isolation, k>=5, audit chain, and OpenAPI."""

from __future__ import annotations

from fastapi.testclient import TestClient
from hypothesis import given
from hypothesis import strategies as st

from mool_api.domain.guardrails import (
    sanitize_log_text,
    suppress_small_cell,
    verify_audit_chain,
)
from mool_api.main import app


def _login(client: TestClient, username: str, password: str) -> str:
    resp = client.post("/v1/auth/login", json={"username": username, "password": password})
    assert resp.status_code == 200
    return str(resp.json()["csrf_token"])


def test_security_headers_and_unauthenticated_block() -> None:
    """Verify OWASP security headers and 401 on unauthenticated access."""
    client = TestClient(app)
    res = client.get("/v1/issues")
    assert res.status_code == 401
    assert res.headers["X-Content-Type-Options"] == "nosniff"
    assert res.headers["X-Frame-Options"] == "DENY"
    assert "default-src 'self'" in res.headers["Content-Security-Policy"]
    assert "max-age=" in res.headers["Strict-Transport-Security"]


def test_department_isolation_and_small_cell_suppression() -> None:
    """Verify dept_A officer cannot see dept_B data or k<5 cells or Admin endpoints."""
    client = TestClient(app)
    _login(client, "phe_officer", "mool-officer-demo!")

    issues_res = client.get("/v1/issues")
    assert issues_res.status_code == 200
    payload = issues_res.json()
    assert payload["is_synthetic"] is True
    for item in payload["items"]:
        assert item["department"] == "Public Health Engineering"
        assert item["complaint_count"] >= 5

    # Cross-department access must be denied/not found
    assert client.get("/v1/issues/CLU-FOO-FPS4410").status_code == 404
    # Small cell (<5) must never be returned
    assert client.get("/v1/issues/CLU-PUB-SMALLCELL").status_code == 404
    # Admin endpoints forbidden for officers
    assert client.get("/v1/audit").status_code == 403
    assert client.get("/v1/admin/overview").status_code == 403


def test_csrf_feedback_intervention_and_audit_chain() -> None:
    """Verify CSRF enforcement, officer feedback, intervention creation, and audit hash-chain."""
    client = TestClient(app)
    csrf = _login(client, "phe_officer", "mool-officer-demo!")

    # Missing CSRF token must fail with 403
    no_csrf = client.post(
        "/v1/issues/CLU-PUB-HP1042/feedback",
        json={"hypothesis_id": "HYP-PUB-HP1042-ASSET", "decision": "accept"},
    )
    assert no_csrf.status_code == 403

    # Valid feedback with CSRF succeeds
    fb = client.post(
        "/v1/issues/CLU-PUB-HP1042/feedback",
        headers={"X-CSRF-Token": csrf},
        json={
            "hypothesis_id": "HYP-PUB-HP1042-ASSET",
            "decision": "accept",
            "reason_code": "verified",
        },
    )
    assert fb.status_code == 200
    assert fb.json()["status"] == "accepted"

    # Start intervention
    iv = client.post(
        "/v1/interventions",
        headers={"X-CSRF-Token": csrf},
        json={
            "hypothesis_id": "HYP-PUB-HP1042-ASSET",
            "action_title": "Replace cylinder and rod assembly on HP-1042",
            "owner_role": "Block Engineering Officer",
            "review_days": 21,
        },
    )
    assert iv.status_code == 201
    iv_id = iv.json()["id"]

    impact = client.get(f"/v1/interventions/{iv_id}/impact")
    assert impact.status_code == 200
    assert len(impact.json()["series"]) >= 4

    # Admin verifies intact hash-chained audit log
    _login(client, "admin", "mool-admin-demo!")
    audit_res = client.get("/v1/audit")
    assert audit_res.status_code == 200
    entries = audit_res.json()
    assert len(entries) >= 3
    assert verify_audit_chain(entries) is True

    # Tampering breaks verification
    tampered = [dict(e) for e in entries]
    tampered[0]["action"] = "tampered_action"
    assert verify_audit_chain(tampered) is False


def test_viewer_readonly_and_openapi_contract() -> None:
    """Verify viewer cannot mutate state and OpenAPI exposes all /v1 routes."""
    client = TestClient(app)
    csrf = _login(client, "viewer", "mool-viewer-demo!")
    res = client.post(
        "/v1/issues/CLU-PUB-HP1042/feedback",
        headers={"X-CSRF-Token": csrf},
        json={"hypothesis_id": "HYP-PUB-HP1042-ASSET", "decision": "accept"},
    )
    assert res.status_code == 403

    spec = client.get("/v1/openapi.json").json()
    paths = set(spec["paths"].keys())
    for expected in (
        "/v1/health",
        "/v1/ingest",
        "/v1/issues",
        "/v1/issues/{cluster_id}",
        "/v1/issues/{cluster_id}/feedback",
        "/v1/alerts",
        "/v1/interventions",
        "/v1/interventions/{intervention_id}/impact",
        "/v1/metrics/eval",
        "/v1/audit",
    ):
        assert expected in paths


@given(count=st.integers(min_value=0, max_value=500))
def test_property_k_anonymity_suppression(count: int) -> None:
    """Property test: small-cell suppression never returns counts < 5."""
    res = suppress_small_cell(count, k=5)
    if count < 5:
        assert res is None
    else:
        assert res == count


def test_log_sanitization_scrubs_pii() -> None:
    """Verify log sanitizer removes Indian phones, PAN, Aadhaar, and email."""
    raw = "User 9876543210 PAN ABCDE1234F Aadhaar 2345 6789 0126 email a@b.com"
    clean = sanitize_log_text(raw)
    for secret in ("9876543210", "ABCDE1234F", "2345 6789 0126", "a@b.com"):
        assert secret not in clean


def test_admin_ingest_alerts_eval_and_rls_helper() -> None:
    """Verify admin ingest, alerts, eval metrics, logout, and RLS context helper."""
    from unittest.mock import MagicMock

    from mool_api.infra.models import Base
    from mool_api.infra.rls import apply_rls_context

    assert "grievances_redacted" in Base.metadata.tables
    assert "audit_log" in Base.metadata.tables

    mock_session = MagicMock()
    apply_rls_context(mock_session, "dept_officer", "Public Health Engineering")
    assert mock_session.execute.call_count == 2

    client = TestClient(app)
    csrf = _login(client, "admin", "mool-admin-demo!")
    assert client.get("/v1/auth/me").status_code == 200
    assert client.get("/v1/alerts").status_code == 200
    assert client.get("/v1/metrics/eval").status_code == 200
    assert client.get("/v1/admin/overview").status_code == 200

    ingest = client.post(
        "/v1/ingest",
        headers={"X-CSRF-Token": csrf},
        json={"source_path": "data/synthetic_grievances.parquet"},
    )
    assert ingest.status_code == 200
    assert ingest.json()["valid_rows"] == 30000

    out = client.post("/v1/auth/logout", headers={"X-CSRF-Token": csrf})
    assert out.status_code == 200
    assert client.get("/v1/auth/me").status_code == 401
