"""Minimal user memory."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class UserMemory:
    def __init__(self, workspace: str | Path, user_id: str):
        self.path = Path(workspace).resolve() / "users" / user_id / "memory.json"
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def load(self) -> dict[str, Any]:
        if not self.path.exists():
            return {}
        return json.loads(self.path.read_text(encoding="utf-8"))

    def save(self, data: dict[str, Any]) -> None:
        self.path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    def summary(self) -> str:
        data = self.load()
        if not data:
            return "No saved user preferences."
        return "; ".join(f"{key}: {value}" for key, value in sorted(data.items()))
