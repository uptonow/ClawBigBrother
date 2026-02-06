"""Consume events from Redis Streams; run policy; persist event + decision; add to review if HOLD."""

import asyncio
from clawbigbrother.config import get_settings
from clawbigbrother.db.session import init_async_engine, async_session_factory
from clawbigbrother.logging_config import configure_logging, get_logger
from clawbigbrother.models.decisions import Outcome
from clawbigbrother.services.event_bus import EventBus
from clawbigbrother.services.event_repo import EventRepository
from clawbigbrother.services.policy_engine import PolicyEngine

logger = get_logger(__name__)


async def process_event(event, decision, session, repo: EventRepository) -> None:
    """Persist event and decision; add to review queue if HOLD."""
    await repo.save_event(session, event)
    await repo.save_decision(session, decision)
    if decision.outcome == Outcome.HOLD:
        await repo.add_review_item(
            session,
            event_id=event.event_id,
            decision_id=decision.decision_id,
            payload_preview=event.context.content_preview if event.context else None,
        )
    await session.commit()


async def run_consumer() -> None:
    """Loop: consume from Redis, evaluate, persist."""
    configure_logging()
    init_async_engine()
    settings = get_settings()
    bus = EventBus()
    await bus.connect()
    await bus.ensure_consumer_group()
    policy = PolicyEngine()
    policy.reload_policy()
    repo = EventRepository()
    logger.info("event_consumer_started")

    while True:
        try:
            async for msg_id, event in bus.consume_events(block_ms=5000, count=10):
                try:
                    decision = policy.evaluate(event)
                    async with async_session_factory() as session:
                        await process_event(event, decision, session, repo)
                    logger.info(
                        "event_processed",
                        event_id=event.event_id,
                        outcome=decision.outcome.value,
                        msg_id=msg_id,
                    )
                except Exception as e:
                    logger.exception("event_process_failed", event_id=event.event_id, error=str(e))
        except asyncio.CancelledError:
            break
        except Exception as e:
            logger.warning("consumer_loop_error", error=str(e))
            await asyncio.sleep(5)
    await bus.disconnect()
    logger.info("event_consumer_stopped")
