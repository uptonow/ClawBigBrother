"""Pytest fixtures: app, client, settings override."""

import os
from collections.abc import AsyncGenerator, Generator

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from httpx import ASGITransport, AsyncClient

# Prefer in-memory / mock for unit tests; integration can use testcontainers
os.environ.setdefault("CLAWBB_DATABASE_URL", "postgresql+asyncpg://clawbb:clawbb@localhost:5432/clawbb_test")
os.environ.setdefault("CLAWBB_REDIS_URL", "redis://localhost:6379/1")
os.environ.setdefault("CLAWBB_POLICIES_PATH", "config/policies.yaml")


@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    """Synchronous test client (no lifespan for DB/Redis)."""
    from clawbigbrother.main import app
    with TestClient(app) as c:
        yield c


@pytest_asyncio.fixture
async def async_client() -> AsyncGenerator[AsyncClient, None]:
    """Async HTTP client."""
    from clawbigbrother.main import app
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as ac:
        yield ac
