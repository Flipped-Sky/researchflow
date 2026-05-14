"""Typed ResearchFlow data structures."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field, is_dataclass
from datetime import datetime, timezone
from typing import Any


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def to_dict(value: Any) -> Any:
    if is_dataclass(value):
        return asdict(value)
    if isinstance(value, list):
        return [to_dict(item) for item in value]
    if isinstance(value, dict):
        return {key: to_dict(item) for key, item in value.items()}
    return value


@dataclass
class ResearchTask:
    task_id: str
    topic: str
    created_at: str = field(default_factory=now_iso)
    updated_at: str = field(default_factory=now_iso)


@dataclass
class ResearchPlan:
    topic: str
    research_questions: list[str]
    search_keywords: list[str]
    expected_sections: list[str]
    success_criteria: list[str]
    suggested_source_types: list[str]


@dataclass
class SourceInsight:
    source_url: str
    title: str
    summary: str
    key_points: list[str]
    evidence: list[str]
    source_type: str = "web_page"


@dataclass
class SourceEvaluation:
    source_url: str
    credibility: str
    relevance: str
    freshness: str
    issues: list[str] = field(default_factory=list)


@dataclass
class ResearchReport:
    title: str
    topic: str
    executive_summary: str
    sections: list[dict[str, str]]
    comparison_table: list[dict[str, str]]
    limitations: list[str]
    sources: list[dict[str, str]]


@dataclass
class WorkflowTrace:
    events: list[dict[str, Any]] = field(default_factory=list)

    def add(self, step: str, message: str, **data: Any) -> None:
        event = {"timestamp": now_iso(), "step": step, "message": message}
        if data:
            event["data"] = data
        self.events.append(event)


@dataclass
class WorkflowState:
    task_id: str
    topic: str
    status: str = "initialized"
    current_step: str = "initialized"
    completed_steps: list[str] = field(default_factory=list)
    research_plan: ResearchPlan | None = None
    source_insights: list[SourceInsight] = field(default_factory=list)
    source_evaluations: list[SourceEvaluation] = field(default_factory=list)
    report: ResearchReport | None = None
    report_path: str | None = None
    trace: WorkflowTrace = field(default_factory=WorkflowTrace)
    created_at: str = field(default_factory=now_iso)
    updated_at: str = field(default_factory=now_iso)

    def mark(self, step: str, message: str) -> None:
        self.current_step = step
        if step not in self.completed_steps:
            self.completed_steps.append(step)
        self.updated_at = now_iso()
        self.trace.add(step, message)


def workflow_state_from_dict(data: dict[str, Any]) -> WorkflowState:
    return WorkflowState(
        task_id=data["task_id"],
        topic=data["topic"],
        status=data.get("status", "initialized"),
        current_step=data.get("current_step", "initialized"),
        completed_steps=list(data.get("completed_steps", [])),
        research_plan=ResearchPlan(**data["research_plan"]) if data.get("research_plan") else None,
        source_insights=[SourceInsight(**item) for item in data.get("source_insights", [])],
        source_evaluations=[SourceEvaluation(**item) for item in data.get("source_evaluations", [])],
        report=ResearchReport(**data["report"]) if data.get("report") else None,
        report_path=data.get("report_path"),
        trace=WorkflowTrace(events=list(data.get("trace", {}).get("events", []))),
        created_at=data.get("created_at", now_iso()),
        updated_at=data.get("updated_at", now_iso()),
    )
