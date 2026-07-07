"""ResearchFlow JSON state store."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from researchflow.app.schemas import WorkflowState, to_dict, workflow_state_from_dict


def task_id_for_topic(topic: str) -> str:
    return "research_" + hashlib.sha1(topic.encode("utf-8")).hexdigest()[:10]


class ResearchStateStore:
    def __init__(self, workspace: str | Path, user_id: str):
        self.root = Path(workspace).resolve() / "users" / user_id / "research_runs"
        self.root.mkdir(parents=True, exist_ok=True)

    def state_path(self, task_id: str) -> Path:
        return self.root / f"{task_id}.json"

    def report_path(self, task_id: str) -> Path:
        return self.root / f"{task_id}_report.md"

    def save(self, state: WorkflowState) -> None:
        path = self.state_path(state.task_id)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(to_dict(state), ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(path)

    def load(self, task_id: str) -> WorkflowState | None:
        path = self.state_path(task_id)
        if not path.exists():
            return None
        return workflow_state_from_dict(json.loads(path.read_text(encoding="utf-8")))

    def save_report(self, task_id: str, content: str) -> str:
        path = self.report_path(task_id)
        path.write_text(content, encoding="utf-8")
        return str(path)


def build_research_state_summary(state: WorkflowState | None) -> str:
    if state is None:
        return "No active ResearchFlow task state found."
    last_trace_event = state.trace.events[-1] if state.trace.events else None
    lines = [
        f"task_id: {state.task_id}",
        f"topic: {state.topic}",
        f"has_plan: {state.research_plan is not None}",
        f"source_insights_count: {len(state.source_insights)}",
        f"source_evaluations_count: {len(state.source_evaluations)}",
        f"report_path: {state.report_path or ''}",
        f"last_trace_event: {last_trace_event or ''}",
    ]
    return "\n".join(lines)
