"""Daily report job: aggregate last 24h, store report."""

import asyncio
from clawbigbrother.config import get_settings
from clawbigbrother.db.session import init_async_engine, async_session_factory
from clawbigbrother.logging_config import configure_logging, get_logger
from clawbigbrother.services.report_service import ReportService

logger = get_logger(__name__)


async def run_daily_report_once() -> None:
    """Generate one daily report."""
    configure_logging()
    init_async_engine()
    async with async_session_factory() as session:
        service = ReportService()
        report = await service.generate_daily_report(session)
        await session.commit()
        logger.info("daily_report_generated", report_id=report.report_id)


async def run_daily_report_loop(interval_hours: float = 24.0) -> None:
    """Run daily report every interval_hours."""
    configure_logging()
    logger.info("daily_report_loop_started", interval_hours=interval_hours)
    while True:
        try:
            await run_daily_report_once()
        except Exception as e:
            logger.exception("daily_report_failed", error=str(e))
        await asyncio.sleep(interval_hours * 3600)
