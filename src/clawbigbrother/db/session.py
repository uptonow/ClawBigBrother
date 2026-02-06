"""Async SQLAlchemy engine and session factory with reconnection support."""

from collections.abc import AsyncGenerator
from typing import Optional

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.ext.asyncio import AsyncEngine

from clawbigbrother.config import get_settings

_engine: Optional[AsyncEngine] = None
_async_session_factory: Optional[async_sessionmaker[AsyncSession]] = None


def init_async_engine() -> None:
    """Create async engine and session factory. Idempotent."""
    global _engine, _async_session_factory
    if _engine is not None:
        return
    settings = get_settings()
    # Use NullPool in tests if needed; for production connection pool is fine
    _engine = create_async_engine(
        settings.database_url,
        echo=settings.debug,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=10,
    )
    _async_session_factory = async_sessionmaker(
        _engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
    )


async def get_async_session() -> AsyncGenerator[AsyncSession, None]:
    """Dependency: yield an async session."""
    if _async_session_factory is None:
        init_async_engine()
    assert _async_session_factory is not None
    async with _async_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


# Expose for workers
def async_session_factory() -> async_sessionmaker[AsyncSession]:
    """Return the session factory (call init_async_engine first)."""
    if _async_session_factory is None:
        init_async_engine()
    assert _async_session_factory is not None
    return _async_session_factory
