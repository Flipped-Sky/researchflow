"""JSONL session persistence."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class SessionStore:
    def __init__(self, workspace: str | Path, user_id: str, session_id: str):
        self.root = Path(workspace).resolve() / "users" / user_id / "sessions" / session_id
        self.root.mkdir(parents=True, exist_ok=True)
        self.history_path = self.root / "history.jsonl"
        self.meta_path = self.root / "meta.json"
        if not self.meta_path.exists():
            self.meta_path.write_text(
                json.dumps({"created_at": datetime.now(timezone.utc).isoformat()}, indent=2),
                encoding="utf-8",
            )

    def load(self, limit: int | None = None) -> list[dict[str, Any]]:
        if not self.history_path.exists():
            return []
        rows = [
            json.loads(line)
            for line in self.history_path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        return rows[-limit:] if limit else rows

    def append(self, message: dict[str, Any]) -> None:
        with self.history_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(message, ensure_ascii=False) + "\n")

    def append_many(self, messages: list[dict[str, Any]]) -> None:
        for message in messages:
            self.append(message)
