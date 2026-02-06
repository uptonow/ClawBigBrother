#!/usr/bin/env python3
"""
Run ClawBigBrother API + event consumer + filesystem watcher + daily report in one process.
Use for local dev; production should use docker-compose (separate API and worker containers).
"""

import asyncio
import signal
import sys

from clawbigbrother.logging_config import configure_logging, get_logger

logger = get_logger(__name__)


async def main() -> None:
    """Start API (uvicorn in subprocess), worker loop, watcher, report loop."""
    configure_logging()
    # For true "run forever" we'd start uvicorn in a thread/process and run workers in asyncio.
    # Here we only run the event consumer so you can run API separately: uvicorn clawbigbrother.main:app
    from clawbigbrother.workers.event_consumer import run_consumer
    logger.info("Starting event consumer only. Run API with: uvicorn clawbigbrother.main:app --host 0.0.0.0")
    await run_consumer()


if __name__ == "__main__":
    asyncio.run(main())
