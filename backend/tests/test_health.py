"""Phase 1 tests for FastAPI foundation, health/status, CORS, and security headers."""

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import app

client = TestClient(app)


def test_root_health_returns_ok() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["service"] == "ScholarScout AI"
    assert "timestamp" in payload


def test_api_v1_health_returns_ok() -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_api_v1_status_reports_honest_unconfigured_state() -> None:
    response = client.get("/api/v1/status")
    assert response.status_code == 200
    payload = response.json()
    assert payload["mode"] in {"degraded", "foundation"}
    components = payload["components"]
    assert components["backend"]["state"] == "online"
    assert components["database"]["state"] == "not_configured"
    assert components["auth"]["state"] == "not_configured"
    assert components["ollama"]["state"] == "not_configured"
    assert components["research"]["state"] == "not_configured"
    assert components["scheduler"]["state"] == "not_configured"


def test_status_does_not_leak_secrets() -> None:
    response = client.get("/api/v1/status")
    body = response.text.lower()
    assert "service_role" not in body
    assert "jwt_secret" not in body


def test_security_headers_present() -> None:
    response = client.get("/health")
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["referrer-policy"] == "strict-origin-when-cross-origin"


def test_cors_strips_wildcard_origins() -> None:
    settings = Settings(cors_origins="*, http://localhost:5173, https://example.pages.dev")
    assert settings.cors_origin_list == [
        "http://localhost:5173",
        "https://example.pages.dev",
    ]


def test_cors_allows_configured_local_origin() -> None:
    response = client.options(
        "/api/v1/status",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"
