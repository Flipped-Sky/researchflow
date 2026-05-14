"""Configuration for ResearchFlow Agent."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass
class ProviderConfig:
    api_key: str = ""
    base_url: str = "https://api.openai.com/v1"
    model: str = "gpt-4o-mini"
    timeout: int = 60


@dataclass
class RuntimeConfig:
    workspace: Path
    provider: ProviderConfig
    max_iterations: int = 8
    max_tool_result_chars: int = 12000


def load_config(workspace: str | Path | None = None) -> RuntimeConfig:
    root = Path(workspace or os.environ.get("RESEARCHFLOW_WORKSPACE", ".")).resolve()
    provider = ProviderConfig(
        api_key=os.environ.get("OPENAI_API_KEY", ""),
        base_url=os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1"),
        model=os.environ.get("MODEL_NAME", "gpt-4o-mini"),
    )
    return RuntimeConfig(workspace=root, provider=provider)
