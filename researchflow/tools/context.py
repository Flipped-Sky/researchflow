"""Tool construction context."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ToolContext:
    workspace: Path
    user_id: str
    session_id: str
