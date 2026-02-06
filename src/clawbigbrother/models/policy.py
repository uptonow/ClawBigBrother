"""Policy YAML schema (Pydantic) for loading config/policies.yaml."""

from pathlib import Path
from typing import Optional

from pydantic import BaseModel, Field


class PolicyConfig(BaseModel):
    """Root policy configuration loaded from YAML."""

    domain_allowlist: list[str] = Field(default_factory=list, alias="domain_allowlist")
    domain_blocklist: list[str] = Field(default_factory=list, alias="domain_blocklist")
    action_type_blocklist: list[str] = Field(
        default_factory=list, alias="action_type_blocklist"
    )
    keyword_blocklist: list[str] = Field(default_factory=list, alias="keyword_blocklist")
    risk_hold_threshold: Optional[int] = Field(default=None, ge=0, le=100)
    deny_command_exec_by_default: bool = Field(default=True, alias="deny_command_exec_by_default")

    model_config = {"populate_by_name": True}


def load_policies(path: Path) -> PolicyConfig:
    """Load and parse policies from YAML file."""
    import yaml

    if not path.exists():
        return PolicyConfig()
    with open(path, encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    return PolicyConfig.model_validate(data)
