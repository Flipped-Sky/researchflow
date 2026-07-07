"""JSONL session persistence with summary compaction."""

from __future__ import annotations

import json
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from researchflow.runtime.memory import (
    DailyMemoryExtractor,
    MemoryExtractor,
    SimpleDailyMemoryExtractor,
    SimpleMemoryExtractor,
    UserMemory,
)

MAX_HISTORY_MESSAGES = 30
KEEP_RECENT_MESSAGES = 10


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class SessionSummarizer(ABC):
    @abstractmethod
    async def summarize(
        self,
        *,
        previous_summary: str,
        messages: list[dict[str, Any]],
    ) -> str:
        ...


class SimpleSessionSummarizer(SessionSummarizer):
    """Deterministic summarizer for tests and offline use."""

    async def summarize(
        self,
        *,
        previous_summary: str,
        messages: list[dict[str, Any]],
    ) -> str:
        lines: list[str] = []
        if previous_summary.strip():
            lines.append(previous_summary.strip())
            lines.append("")
        lines.append(f"Compacted {len(messages)} message(s):")
        for index, message in enumerate(messages, 1):
            role = message.get("role", "unknown")
            content = str(message.get("content", ""))
            if not content and message.get("tool_calls"):
                content = f"tool_calls={message['tool_calls']}"
            lines.append(f"{index}. {role}: {content[:240]}")
        return "\n".join(lines).strip() + "\n"


class LLMSessionSummarizer(SessionSummarizer):
    """Provider-backed summarizer for real runtime use."""

    def __init__(self, provider: Any, model: str | None = None):
        self.provider = provider
        self.model = model

    async def summarize(
        self,
        *,
        previous_summary: str,
        messages: list[dict[str, Any]],
    ) -> str:
        prompt = (
            "Merge the previous session summary with the new messages. "
            "Keep durable user preferences, research decisions, source choices, "
            "open questions, and important tool results.\n\n"
            f"Previous summary:\n{previous_summary or '(none)'}\n\n"
            f"New messages:\n{json.dumps(messages, ensure_ascii=False, indent=2)}"
        )
        response = await self.provider.chat(
            [{"role": "user", "content": prompt}],
            tools=[],
            model=self.model,
        )
        return (response.content or "").strip() + "\n"


class SessionStore:
    def __init__(self, workspace: str | Path, user_id: str, session_id: str):
        self.workspace = Path(workspace).resolve()
        self.user_id = user_id
        self.session_id = session_id
        self.root = self.workspace / "users" / user_id / "sessions" / session_id
        self.root.mkdir(parents=True, exist_ok=True)
        self.history_path = self.root / "history.jsonl"
        self.meta_path = self.root / "meta.json"
        self.summary_path = self.root / "summary.md"
        if not self.meta_path.exists():
            self.save_meta({
                "created_at": _now(),
                "updated_at": _now(),
                "summary_path": str(self.summary_path),
                "summary_until_index": 0,
                "active_task_id": None,
            })
        else:
            self._ensure_meta_fields()

    def load(self, limit: int | None = None) -> list[dict[str, Any]]:
        if not self.history_path.exists():
            return []
        rows: list[dict[str, Any]] = []
        for line in self.history_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue
        return rows[-limit:] if limit else rows

    def append(self, message: dict[str, Any]) -> None:
        with self.history_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(message, ensure_ascii=False) + "\n")

    def append_many(self, messages: list[dict[str, Any]]) -> None:
        for message in messages:
            self.append(message)

    def load_meta(self) -> dict[str, Any]:
        if not self.meta_path.exists():
            return {}
        return json.loads(self.meta_path.read_text(encoding="utf-8"))

    def save_meta(self, meta: dict[str, Any]) -> None:
        meta["updated_at"] = _now()
        self.meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    def _ensure_meta_fields(self) -> None:
        meta = self.load_meta()
        changed = False
        defaults = {
            "summary_path": str(self.summary_path),
            "summary_until_index": 0,
            "active_task_id": None,
            "updated_at": _now(),
        }
        for key, value in defaults.items():
            if key not in meta:
                meta[key] = value
                changed = True
        if changed:
            self.save_meta(meta)

    def load_summary(self) -> str:
        if not self.summary_path.exists():
            return ""
        return self.summary_path.read_text(encoding="utf-8")

    def recent_messages(self, keep: int = KEEP_RECENT_MESSAGES) -> list[dict[str, Any]]:
        meta = self.load_meta()
        summary_until = int(meta.get("summary_until_index", 0))
        return self.load()[summary_until:][-keep:]

    def set_active_task_id(self, task_id: str | None) -> None:
        meta = self.load_meta()
        meta["active_task_id"] = task_id
        self.save_meta(meta)

    async def compact_if_needed(
        self,
        summarizer: SessionSummarizer | None = None,
        memory_extractor: MemoryExtractor | None = None,
        daily_memory_extractor: DailyMemoryExtractor | None = None,
        *,
        max_history_messages: int = MAX_HISTORY_MESSAGES,
        keep_recent_messages: int = KEEP_RECENT_MESSAGES,
    ) -> bool:
        summarizer = summarizer or SimpleSessionSummarizer()
        memory_extractor = memory_extractor or SimpleMemoryExtractor()
        daily_memory_extractor = daily_memory_extractor or SimpleDailyMemoryExtractor()
        history = self.load()
        meta = self.load_meta()
        summary_until = int(meta.get("summary_until_index", 0))
        uncompressed = len(history) - summary_until
        if uncompressed <= max_history_messages:
            return False

        compact_end = max(summary_until, len(history) - keep_recent_messages)
        messages_to_compact = history[summary_until:compact_end]
        if not messages_to_compact:
            return False

        previous_summary = self.load_summary()
        merged = await summarizer.summarize(
            previous_summary=previous_summary,
            messages=messages_to_compact,
        )
        self.summary_path.write_text(merged, encoding="utf-8")
        meta["summary_path"] = str(self.summary_path)
        meta["summary_until_index"] = compact_end
        self.save_meta(meta)
        memory = UserMemory(self.workspace, self.user_id)
        daily_entries = await daily_memory_extractor.extract(
            messages=messages_to_compact,
            summary=merged,
            source="session_compaction",
        )
        memory.append_daily_entries(daily_entries)
        candidates = await memory_extractor.extract(messages=messages_to_compact, summary=merged)
        memory.merge_candidates(candidates)
        return True

    async def flush_recent_to_daily_memory(
        self,
        daily_memory_extractor: DailyMemoryExtractor | None = None,
    ) -> bool:
        daily_memory_extractor = daily_memory_extractor or SimpleDailyMemoryExtractor()
        messages = self.recent_messages()
        entries = await daily_memory_extractor.extract(
            messages=messages,
            summary=self.load_summary(),
            source="turn_end",
        )
        if not entries:
            return False
        UserMemory(self.workspace, self.user_id).append_daily_entries(entries)
        return True
