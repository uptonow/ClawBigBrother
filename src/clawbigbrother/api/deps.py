"""FastAPI dependencies: session, event bus, policy engine, repo."""

from collections.abc import AsyncGenerator

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from clawbigbrother.db.session import get_async_session
from clawbigbrother.services.event_bus import EventBus
from clawbigbrother.services.event_repo import EventRepository
from clawbigbrother.services.policy_engine import PolicyEngine

_event_bus: EventBus | None = None
_policy_engine: PolicyEngine | None = None
_event_repo: EventRepository | None = None


async def get_event_bus() -> EventBus:
    """Singleton EventBus; connect on first use."""
    global _event_bus
    if _event_bus is None:
        _event_bus = EventBus()
        await _event_bus.connect()
    return _event_bus


def get_policy_engine() -> PolicyEngine:
    """Singleton PolicyEngine."""
    global _policy_engine
    if _policy_engine is None:
        _policy_engine = PolicyEngine()
        _policy_engine.reload_policy()
    return _policy_engine


def get_event_repo() -> EventRepository:
    """EventRepository (stateless)."""
    global _event_repo
    if _event_repo is None:
        _event_repo = EventRepository()
    return _event_repo


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Database session dependency."""
    async for session in get_async_session():
        yield session
