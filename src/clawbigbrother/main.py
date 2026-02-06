"""FastAPI app: routes, lifespan, healthchecks."""

from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from clawbigbrother.api.deps import get_event_bus
from clawbigbrother.api.gate import router as gate_router
from clawbigbrother.api.ingest import router as ingest_router
from clawbigbrother.api.reports import router as reports_router
from clawbigbrother.api.review import router as review_router
from clawbigbrother.api.social import router as social_router
from clawbigbrother.api.ui import router as ui_router
from clawbigbrother.config import get_settings
from clawbigbrother.db.session import init_async_engine
from clawbigbrother.logging_config import configure_logging, get_logger

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Startup: init DB, Redis; shutdown: disconnect."""
    configure_logging()
    init_async_engine()
    bus = await get_event_bus()
    await bus.ensure_consumer_group()
    logger.info("app_started")
    yield
    import clawbigbrother.api.deps as deps
    if deps._event_bus:
        await deps._event_bus.disconnect()
    logger.info("app_stopped")


def create_app() -> FastAPI:
    """Create and configure FastAPI application."""
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        description="AI supervisor: observe, decide, intervene, audit",
        version="0.1.0",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(ingest_router)
    app.include_router(gate_router)
    app.include_router(review_router)
    app.include_router(social_router)
    app.include_router(reports_router)
    app.include_router(ui_router)

    @app.get("/health")
    async def health() -> dict[str, str]:
        """Healthcheck: basic liveness."""
        return {"status": "ok"}

    @app.get("/health/ready")
    async def ready() -> dict[str, str]:
        """Readiness: DB and Redis connectivity."""
        try:
            from sqlalchemy import text
            from clawbigbrother.db.session import async_session_factory
            async with async_session_factory() as session:
                await session.execute(text("SELECT 1"))
        except Exception as e:
            logger.warning("ready_db_failed", error=str(e))
            return {"status": "not_ready", "reason": "db"}
        try:
            bus = await get_event_bus()
            await bus._get_client().ping()
        except Exception as e:
            logger.warning("ready_redis_failed", error=str(e))
            return {"status": "not_ready", "reason": "redis"}
        return {"status": "ok"}

    return app


app = create_app()
