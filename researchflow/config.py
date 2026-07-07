"""Configuration for ResearchFlow Agent."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass
class ProviderConfig:
    api_key: str = ""
    base_url: str = "https://api.openai.com/v1"
    model: str = "deepseek-v4-pro"
    timeout: int = 60


@dataclass
class RuntimeConfig:
    workspace: Path
    provider: ProviderConfig
    max_iterations: int = 8
    max_tool_result_chars: int = 12000


def load_env_file(path: str | Path = ".env") -> None:
    env_path = Path(path)
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def load_config(workspace: str | Path | None = None) -> RuntimeConfig:
    load_env_file()
    root = Path(workspace or os.environ.get("RESEARCHFLOW_WORKSPACE", ".")).resolve()
    provider = ProviderConfig(
        api_key=os.environ.get("OPENAI_API_KEY", ""),
        base_url=os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1"),
        model=os.environ.get("MODEL_NAME", "deepseek-v4-pro"),
    )
    return RuntimeConfig(workspace=root, provider=provider)
