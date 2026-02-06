"""API tests: health, ingest (mock bus), gate (policy only)."""

import pytest
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient


@pytest.fixture
def client_no_redis() -> TestClient:
    """Client with mocked Redis so we don't need Redis for ingest or lifespan."""
    bus = AsyncMock()
    bus.publish = AsyncMock(return_value="0-0")
    bus.connect = AsyncMock()
    bus.ensure_consumer_group = AsyncMock()
    bus._get_client = None

    async def fake_get_event_bus():
        return bus

    # Patch before importing app so lifespan uses mock (no real Redis)
    with patch("clawbigbrother.api.deps.get_event_bus", fake_get_event_bus):
        import clawbigbrother.api.deps as deps
        deps._event_bus = None
        from clawbigbrother.main import app
        with TestClient(app) as c:
            yield c


def test_health(client_no_redis: TestClient) -> None:
    """Health endpoint returns ok."""
    r = client_no_redis.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_ingest_openclaw(client_no_redis: TestClient) -> None:
    """Ingest openclaw payload returns event_id."""
    r = client_no_redis.post(
        "/ingest/openclaw",
        json={
            "actor": {"agent_id": "a1"},
            "action": {"type": "WEB_REQUEST", "target": "https://example.com"},
        },
    )
    assert r.status_code == 200, r.text
    data = r.json()
    assert "event_id" in data
    assert data["status"] == "accepted"


def test_ingest_proxy(client_no_redis: TestClient) -> None:
    """Ingest proxy log returns event_id."""
    r = client_no_redis.post(
        "/ingest/proxy",
        json={
            "url": "https://api.example.com/path",
            "method": "GET",
            "domain": "api.example.com",
            "status": 200,
        },
    )
    assert r.status_code == 200
    assert r.json()["status"] == "accepted"


def test_gate_decision_allow(client_no_redis: TestClient) -> None:
    """Gate decision for safe URL returns outcome."""
    r = client_no_redis.get(
        "/gate/decision",
        params={"actor_id": "a1", "url": "https://api.safe.com/ok", "method": "GET"},
    )
    assert r.status_code == 200
    data = r.json()
    assert "outcome" in data
    assert data["outcome"] in ("ALLOW", "DENY", "HOLD", "RATE_LIMIT")
    assert "request_id" in data
