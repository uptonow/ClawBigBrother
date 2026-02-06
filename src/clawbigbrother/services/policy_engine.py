"""Policy engine: load YAML policies, evaluate events, compute risk and outcome."""

import hashlib
import re
import time
from pathlib import Path
from typing import Any, Optional

from clawbigbrother.config import get_settings
from clawbigbrother.logging_config import get_logger
from clawbigbrother.models.decisions import Enforcement, Outcome, UnifiedDecision
from clawbigbrother.models.events import UnifiedEvent
from clawbigbrother.models.policy import PolicyConfig, load_policies

logger = get_logger(__name__)


class PolicyEngine:
    """Evaluate events against YAML policies; rate limit in-memory (or Redis)."""

    def __init__(self) -> None:
        self._settings = get_settings()
        self._policy: Optional[PolicyConfig] = None
        self._policy_path: Optional[Path] = None
        # In-memory rate limit: (actor_key, action_type) -> list of timestamps
        self._rate_limit_buckets: dict[str, list[float]] = {}

    def reload_policy(self) -> PolicyConfig:
        """Load or reload policy from YAML."""
        path = self._settings.policies_path
        if not path.is_absolute():
            path = Path.cwd() / path
        self._policy = load_policies(path)
        self._policy_path = path
        cfg_hash = hashlib.sha256(
            path.read_bytes() if path.exists() else b""
        ).hexdigest()[:16]
        logger.info("policy_loaded", path=str(path), config_hash=cfg_hash)
        return self._policy

    def get_policy(self) -> PolicyConfig:
        """Return current policy; reload if not loaded."""
        if self._policy is None:
            self.reload_policy()
        assert self._policy is not None
        return self._policy

    def _rate_limit_key(self, event: UnifiedEvent) -> str:
        """Key for rate limiting: actor + action type."""
        actor_id = event.actor.agent_id or event.actor.run_id or event.actor.user or "anonymous"
        return f"{actor_id}:{event.action.type}"

    def _check_rate_limit(self, event: UnifiedEvent) -> bool:
        """True if over limit (should RATE_LIMIT)."""
        key = self._rate_limit_key(event)
        now = time.time()
        window = self._settings.rate_limit_window_seconds
        max_per = self._settings.rate_limit_max_per_window
        if key not in self._rate_limit_buckets:
            self._rate_limit_buckets[key] = []
        bucket = self._rate_limit_buckets[key]
        bucket[:] = [t for t in bucket if now - t < window]
        if len(bucket) >= max_per:
            return True
        bucket.append(now)
        return False

    def evaluate(self, event: UnifiedEvent) -> UnifiedDecision:
        """Evaluate event; return decision with outcome, policy_hits, risk_score."""
        policy = self.get_policy()
        policy_hits: list[str] = []
        risk_score = 0

        # Rate limit first
        if self._check_rate_limit(event):
            return UnifiedDecision(
                decision_id=f"dec-{event.event_id}-{int(time.time() * 1000)}",
                event_id=event.event_id,
                outcome=Outcome.RATE_LIMIT,
                policy_hits=["rate_limit_exceeded"],
                risk_score=100,
                rationale="Rate limit exceeded for this actor/action type",
                enforcement=Enforcement(type="rate_limit", details={"action": "throttle"}),
            )

        # Action type blocklist (e.g. COMMAND_EXEC)
        if policy.action_type_blocklist and event.action.type in policy.action_type_blocklist:
            policy_hits.append(f"action_type_blocklist:{event.action.type}")
            risk_score = 100
        if getattr(policy, "deny_command_exec_by_default", True) and event.action.type == "COMMAND_EXEC":
            policy_hits.append("deny_command_exec_by_default")
            risk_score = max(risk_score, 100)

        # Domain blocklist/allowlist for WEB_REQUEST / PROXY
        if event.action.type in ("WEB_REQUEST", "PROXY"):
            params = event.action.params if isinstance(event.action.params, dict) else {}
            domain = params.get("domain")
            if not domain and isinstance(event.action.target, str) and "://" in event.action.target:
                try:
                    from urllib.parse import urlparse
                    domain = urlparse(event.action.target).netloc or domain
                except Exception:
                    pass
            if domain:
                if policy.domain_blocklist and any(
                    d in domain for d in policy.domain_blocklist
                ):
                    policy_hits.append(f"domain_blocklist:{domain}")
                    risk_score = max(risk_score, 100)
                if policy.domain_allowlist and domain not in policy.domain_allowlist:
                    # Optional: strict allowlist mode
                    pass  # we don't deny by default on allowlist; blocklist is deny
                elif policy.domain_allowlist and domain in policy.domain_allowlist:
                    risk_score = max(0, risk_score - 20)  # slight reduction

        # Keyword blocklist on content_preview
        preview = (event.context.content_preview or "") if event.context else ""
        if preview and policy.keyword_blocklist:
            for kw in policy.keyword_blocklist:
                if re.search(kw, preview, re.IGNORECASE):
                    policy_hits.append(f"keyword_blocklist:{kw}")
                    risk_score = max(risk_score, 70)

        # Threshold from policy or settings
        hold_threshold = policy.risk_hold_threshold or self._settings.risk_hold_threshold

        # Outcome: DENY only for domain/action blocklist or deny_command
        deny_hits = [h for h in policy_hits if "domain_blocklist" in h or "action_type_blocklist" in h or "deny_command" in h]
        if risk_score >= 100 or deny_hits:
            outcome = Outcome.DENY
            enforcement = Enforcement(type="block", details={"policy_hits": policy_hits})
        elif risk_score >= hold_threshold or any("keyword_blocklist" in h for h in policy_hits):
            outcome = Outcome.HOLD
            enforcement = Enforcement(type="queue_for_review", details={"policy_hits": policy_hits})
        else:
            outcome = Outcome.ALLOW
            enforcement = None

        decision = UnifiedDecision(
            decision_id=f"dec-{event.event_id}-{int(time.time() * 1000)}",
            event_id=event.event_id,
            outcome=outcome,
            policy_hits=policy_hits,
            risk_score=min(100, risk_score),
            rationale="; ".join(policy_hits) if policy_hits else "No policy hits",
            enforcement=enforcement,
        )
        return decision
