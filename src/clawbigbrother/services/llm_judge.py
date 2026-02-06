"""LLM Judge stub: no-op implementation with extension points."""

from clawbigbrother.logging_config import get_logger
from clawbigbrother.models.decisions import UnifiedDecision
from clawbigbrother.models.events import UnifiedEvent

logger = get_logger(__name__)


class LLMJudge:
    """Optional LLM-based risk assessment. MVP: no-op."""

    async def evaluate(self, event: UnifiedEvent) -> UnifiedDecision | None:
        """
        Optionally augment or override policy decision with LLM.
        Return None to keep policy decision; return a Decision to override.
        """
        logger.debug("llm_judge_skipped", event_id=event.event_id)
        return None
