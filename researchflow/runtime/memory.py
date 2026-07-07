"""Markdown-based long-term and retrievable memory."""

from __future__ import annotations

import math
import re
import sqlite3
from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _today() -> str:
    return date.today().isoformat()


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[\w]+", text.lower(), flags=re.UNICODE)


def _term_frequency(text: str) -> dict[str, int]:
    counts: dict[str, int] = {}
    for token in _tokenize(text):
        counts[token] = counts.get(token, 0) + 1
    return counts


def _cosine(a: dict[str, int], b: dict[str, int]) -> float:
    if not a or not b:
        return 0.0
    dot = sum(value * b.get(key, 0) for key, value in a.items())
    norm_a = math.sqrt(sum(value * value for value in a.values()))
    norm_b = math.sqrt(sum(value * value for value in b.values()))
    if not norm_a or not norm_b:
        return 0.0
    return dot / (norm_a * norm_b)


@dataclass
class MemoryCandidate:
    key: str
    value: str
    category: str
    confidence: float
    reason: str
    source: str


@dataclass
class DailyMemoryEntry:
    title: str
    content: str
    source: str = "session_compaction"


class MemoryExtractor(ABC):
    @abstractmethod
    async def extract(
        self,
        *,
        messages: list[dict[str, Any]],
        summary: str = "",
    ) -> list[MemoryCandidate]:
        ...


class DailyMemoryExtractor(ABC):
    @abstractmethod
    async def extract(
        self,
        *,
        messages: list[dict[str, Any]],
        summary: str = "",
        source: str = "session_compaction",
    ) -> list[DailyMemoryEntry]:
        ...


class SimpleDailyMemoryExtractor(DailyMemoryExtractor):
    """Extract concise daily memory notes without external LLM calls."""

    async def extract(
        self,
        *,
        messages: list[dict[str, Any]],
        summary: str = "",
        source: str = "session_compaction",
    ) -> list[DailyMemoryEntry]:
        user_lines = [
            str(message.get("content", "")).strip()
            for message in messages
            if message.get("role") == "user" and str(message.get("content", "")).strip()
        ]
        important = [
            line
            for line in user_lines
            if self._is_important(line)
        ]
        if not important and summary.strip():
            important = [summary.strip()]
        if not important:
            return []
        content = "\n".join(f"- {line[:500]}" for line in important[:8])
        return [
            DailyMemoryEntry(
                title=f"Session memory note ({source})",
                content=content,
                source=source,
            )
        ]

    @staticmethod
    def _is_important(text: str) -> bool:
        lowered = text.lower()
        markers = (
            "remember",
            "prefer",
            "preference",
            "researchflow",
            "agent",
            "memory",
            "summary",
            "report",
            "source",
            "markdown",
            "official",
            "comparison",
            "limitation",
            "risk",
            "at least",
            "minimum",
        )
        return any(marker in lowered for marker in markers) or len(text) >= 80


class SimpleMemoryExtractor(MemoryExtractor):
    """Extract stable long-term preferences from compacted messages."""

    async def extract(
        self,
        *,
        messages: list[dict[str, Any]],
        summary: str = "",
    ) -> list[MemoryCandidate]:
        user_text = "\n".join(
            str(message.get("content", ""))
            for message in messages
            if message.get("role") == "user"
        )
        combined = "\n".join([user_text, summary])
        lowered = combined.lower()
        candidates: list[MemoryCandidate] = []

        def add(key: str, value: str, category: str, confidence: float, reason: str) -> None:
            candidates.append(
                MemoryCandidate(
                    key=key,
                    value=value,
                    category=category,
                    confidence=confidence,
                    reason=reason,
                    source="session_compaction",
                )
            )

        if re.search(r"(chinese|中文|用中文|中文回答|中文输出)", combined, re.IGNORECASE):
            add("language", "Chinese", "preference", 0.85, "User asked for Chinese output.")
        if re.search(r"(english|英文|英文回答|英文输出)", combined, re.IGNORECASE):
            add("language", "English", "preference", 0.85, "User asked for English output.")
        if "markdown" in lowered or "md format" in lowered or "md格式" in lowered:
            add("format", "Markdown", "output_format", 0.82, "User prefers Markdown output.")
        if "comparison table" in lowered or "compare table" in lowered or "对比表" in combined:
            add(
                "include_comparison_table",
                "true",
                "research_preference",
                0.78,
                "User prefers comparison tables in research output.",
            )
        if "limitations" in lowered or "risk analysis" in lowered or "局限性" in combined or "风险" in combined:
            add(
                "include_limitations",
                "true",
                "research_preference",
                0.78,
                "User prefers risk and limitations analysis.",
            )
        if "official sources" in lowered or "official source" in lowered or "官方来源" in combined:
            add(
                "prefer_official_sources",
                "true",
                "research_preference",
                0.8,
                "User prefers official sources.",
            )
        if "structured report" in lowered or "structured output" in lowered or "结构化报告" in combined:
            add(
                "report_style",
                "structured",
                "output_format",
                0.8,
                "User prefers structured reports.",
            )

        min_sources_match = re.search(
            r"(?:at least|minimum|至少|最少)\s*(\d+)\s*(?:sources?|个?来源)?",
            combined,
            re.IGNORECASE,
        )
        if min_sources_match:
            add(
                "min_sources",
                min_sources_match.group(1),
                "research_preference",
                0.86,
                "User specified a minimum number of sources.",
            )

        return candidates


class LLMMemoryExtractor(MemoryExtractor):
    """Placeholder for provider-backed long-term memory extraction."""

    def __init__(self, provider: Any | None = None):
        self.provider = provider

    async def extract(
        self,
        *,
        messages: list[dict[str, Any]],
        summary: str = "",
    ) -> list[MemoryCandidate]:
        if self.provider is None:
            return []
        raise NotImplementedError("LLM memory extraction is reserved for a provider-backed version.")


class UserMemory:
    """Per-user memory stored as Markdown source files plus a SQLite index."""

    def __init__(self, workspace: str | Path, user_id: str):
        self.user_id = user_id
        self.root = Path(workspace).resolve() / "users" / user_id / "memory"
        self.daily_dir = self.root / "daily"
        self.long_term_path = self.root / "long_term.md"
        self.index_path = self.root / "memory.sqlite"
        self.daily_dir.mkdir(parents=True, exist_ok=True)
        self.root.mkdir(parents=True, exist_ok=True)
        self._init_index()

    def load_long_term(self) -> str:
        if not self.long_term_path.exists():
            return ""
        return self.long_term_path.read_text(encoding="utf-8")

    def summary(self) -> str:
        content = self.load_long_term().strip()
        return content or "No saved long-term memory."

    def append_daily_entries(
        self,
        entries: list[DailyMemoryEntry],
        *,
        day: str | None = None,
    ) -> list[dict[str, Any]]:
        if not entries:
            return []
        day = day or _today()
        path = self.daily_dir / f"{day}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        existing_lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
        if not existing_lines:
            existing_lines = [f"# Daily Memory {day}", ""]
        appended: list[dict[str, Any]] = []
        lines = list(existing_lines)
        for entry in entries:
            start_line = len(lines) + 1
            block = [
                f"## {entry.title}",
                "",
                f"- source: {entry.source}",
                f"- created_at: {_now()}",
                "",
                entry.content.strip(),
                "",
            ]
            lines.extend(block)
            end_line = len(lines)
            appended.append(
                {
                    "source_path": str(path.relative_to(self.root.parent)),
                    "absolute_path": str(path),
                    "start_line": start_line,
                    "end_line": end_line,
                    "title": entry.title,
                    "content": "\n".join(block).strip(),
                }
            )
        path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
        self.index_daily_file(path)
        return appended

    def merge_candidates(self, candidates: list[MemoryCandidate]) -> list[MemoryCandidate]:
        accepted = [candidate for candidate in candidates if self._allowed_candidate(candidate)]
        if not accepted:
            return []
        current = self.load_long_term()
        items = self._parse_long_term_items(current)
        for candidate in accepted:
            existing = items.get(candidate.key)
            if existing and float(existing.get("confidence", 0.0)) > candidate.confidence:
                continue
            items[candidate.key] = {
                "value": candidate.value,
                "category": candidate.category,
                "confidence": candidate.confidence,
                "reason": candidate.reason,
                "source": candidate.source,
                "updated_at": _now(),
            }
        self.long_term_path.write_text(self._render_long_term(items), encoding="utf-8")
        return accepted

    def search(self, query: str, *, limit: int = 5) -> list[dict[str, Any]]:
        query_vector = _term_frequency(query)
        with sqlite3.connect(self.index_path) as conn:
            rows = conn.execute(
                """
                SELECT id, source_path, start_line, end_line, title, content
                FROM memory_chunks
                WHERE user_id = ?
                """,
                (self.user_id,),
            ).fetchall()
        scored: list[dict[str, Any]] = []
        query_terms = set(_tokenize(query))
        for row in rows:
            chunk_id, source_path, start_line, end_line, title, content = row
            content_text = str(content)
            content_terms = set(_tokenize(content_text))
            text_score = len(query_terms & content_terms) / max(len(query_terms), 1)
            vector_score = _cosine(query_vector, _term_frequency(content_text))
            score = 0.5 * text_score + 0.5 * vector_score
            if score <= 0:
                continue
            scored.append(
                {
                    "memory_id": chunk_id,
                    "source_path": source_path,
                    "start_line": start_line,
                    "end_line": end_line,
                    "title": title,
                    "snippet": content_text[:280],
                    "score": round(score, 4),
                    "text_score": round(text_score, 4),
                    "vector_score": round(vector_score, 4),
                }
            )
        return sorted(scored, key=lambda item: item["score"], reverse=True)[:limit]

    def get(self, source_path: str, *, from_line: int, lines: int = 40) -> dict[str, Any]:
        path = self._resolve_memory_path(source_path)
        all_lines = path.read_text(encoding="utf-8").splitlines()
        start = max(from_line, 1)
        end = min(start + max(lines, 1) - 1, len(all_lines))
        content = "\n".join(all_lines[start - 1:end])
        return {
            "source_path": source_path,
            "from_line": start,
            "to_line": end,
            "content": content,
        }

    def index_daily_file(self, path: Path) -> None:
        source_path = str(path.relative_to(self.root.parent))
        lines = path.read_text(encoding="utf-8").splitlines()
        chunks = self._chunk_markdown(lines)
        with sqlite3.connect(self.index_path) as conn:
            conn.execute(
                "DELETE FROM memory_chunks WHERE user_id = ? AND source_path = ?",
                (self.user_id, source_path),
            )
            for index, chunk in enumerate(chunks, 1):
                chunk_id = f"{source_path}:{chunk['start_line']}-{chunk['end_line']}:{index}"
                conn.execute(
                    """
                    INSERT INTO memory_chunks (
                        id, user_id, source_path, start_line, end_line, title, content, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        chunk_id,
                        self.user_id,
                        source_path,
                        chunk["start_line"],
                        chunk["end_line"],
                        chunk["title"],
                        chunk["content"],
                        _now(),
                    ),
                )
            conn.commit()

    def _init_index(self) -> None:
        with sqlite3.connect(self.index_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS memory_chunks (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    source_path TEXT NOT NULL,
                    start_line INTEGER NOT NULL,
                    end_line INTEGER NOT NULL,
                    title TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def _resolve_memory_path(self, source_path: str) -> Path:
        raw = Path(source_path)
        if raw.is_absolute():
            candidate = raw.resolve()
        else:
            candidate = (self.root.parent / raw).resolve()
        if self.root not in candidate.parents and candidate != self.root:
            raise PermissionError("memory_get can only read current user's memory files")
        if not candidate.exists() or not candidate.is_file():
            raise FileNotFoundError(source_path)
        return candidate

    @staticmethod
    def _chunk_markdown(lines: list[str]) -> list[dict[str, Any]]:
        chunks: list[dict[str, Any]] = []
        start = 1
        title = "Daily memory"
        buffer: list[str] = []
        for line_number, line in enumerate(lines, 1):
            if line.startswith("## ") and buffer:
                chunks.append(
                    {
                        "start_line": start,
                        "end_line": line_number - 1,
                        "title": title,
                        "content": "\n".join(buffer).strip(),
                    }
                )
                start = line_number
                buffer = []
            if line.startswith("## "):
                title = line[3:].strip()
            buffer.append(line)
        if buffer:
            chunks.append(
                {
                    "start_line": start,
                    "end_line": len(lines),
                    "title": title,
                    "content": "\n".join(buffer).strip(),
                }
            )
        return [chunk for chunk in chunks if chunk["content"]]

    @staticmethod
    def _parse_long_term_items(content: str) -> dict[str, dict[str, Any]]:
        items: dict[str, dict[str, Any]] = {}
        for line in content.splitlines():
            match = re.match(
                r"- (?P<key>[^:]+): (?P<value>.*?) "
                r"\(category=(?P<category>.*?), confidence=(?P<confidence>[0-9.]+), "
                r"source=(?P<source>.*?), updated_at=(?P<updated_at>.*?)\)",
                line,
            )
            if not match:
                continue
            data = match.groupdict()
            items[data["key"]] = {
                "value": data["value"],
                "category": data["category"],
                "confidence": float(data["confidence"]),
                "reason": "",
                "source": data["source"],
                "updated_at": data["updated_at"],
            }
        return items

    @staticmethod
    def _render_long_term(items: dict[str, dict[str, Any]]) -> str:
        lines = ["# Long-term Memory", ""]
        if not items:
            lines.append("No saved long-term memory.")
            return "\n".join(lines) + "\n"
        for key, item in sorted(items.items()):
            lines.append(
                "- "
                f"{key}: {item['value']} "
                f"(category={item['category']}, confidence={item['confidence']}, "
                f"source={item['source']}, updated_at={item['updated_at']})"
            )
            reason = item.get("reason")
            if reason:
                lines.append(f"  - reason: {reason}")
        return "\n".join(lines) + "\n"

    @staticmethod
    def _allowed_candidate(candidate: MemoryCandidate) -> bool:
        forbidden = (
            "task_id",
            "source_insights",
            "source_evaluations",
            "report_path",
            "trace",
            "web_fetch",
            "report body",
            "temporary question",
        )
        text = " ".join([candidate.key, str(candidate.value), candidate.reason]).lower()
        return not any(token in text for token in forbidden)


def candidates_to_dicts(candidates: list[MemoryCandidate]) -> list[dict[str, Any]]:
    return [asdict(candidate) for candidate in candidates]
