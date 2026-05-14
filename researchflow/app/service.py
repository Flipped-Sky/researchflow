"""ResearchFlow application service with atomic actions."""

from pathlib import Path
from typing import Any

from researchflow.app.evaluator import evaluate_report_quality, evaluate_source_insights
from researchflow.app.extractor import extract_insight_from_content
from researchflow.app.planner import create_plan
from researchflow.app.reporter import generate_report, report_to_markdown
from researchflow.app.router import route_intent
from researchflow.app.schemas import WorkflowState, to_dict
from researchflow.app.state import ResearchStateStore, task_id_for_topic


class ResearchFlowService:
    def __init__(self, workspace: str | Path, user_id: str):
        self.store = ResearchStateStore(workspace, user_id)

    def route_research_intent(self, message: str) -> dict[str, Any]:
        return route_intent(message)

    def create_research_plan(self, topic: str) -> dict[str, Any]:
        state = self.store.load(task_id_for_topic(topic)) or WorkflowState(task_id=task_id_for_topic(topic), topic=topic)
        state.research_plan = create_plan(topic)
        state.status = "planning_complete"
        state.mark("planning", "Created rule-based research plan.")
        self.store.save(state)
        return to_dict(state)

    def extract_page_insights(self, *, task_id: str, source_url: str, title: str, content: str, source_type: str = "web_page") -> dict[str, Any]:
        state = self._load_state(task_id)
        if isinstance(state, dict):
            return state
        insight = extract_insight_from_content(source_url=source_url, title=title, content=content, source_type=source_type)
        state.source_insights.append(insight)
        state.status = "source_insights_added"
        state.mark("source_insights", f"Extracted insight from {source_url}.")
        self.store.save(state)
        return {"task_id": task_id, "insight": to_dict(insight), "state": to_dict(state)}

    def evaluate_sources(self, task_id: str) -> dict[str, Any]:
        state = self._load_state(task_id)
        if isinstance(state, dict):
            return state
        state.source_evaluations = evaluate_source_insights(state.topic, state.source_insights)
        state.status = "sources_evaluated"
        state.mark("source_evaluation", f"Evaluated {len(state.source_evaluations)} source(s).")
        self.store.save(state)
        return to_dict(state)

    def generate_research_report(self, task_id: str) -> dict[str, Any]:
        state = self._load_state(task_id)
        if isinstance(state, dict):
            return state
        state.report = generate_report(state)
        state.status = "report_generated"
        state.mark("report_generation", "Generated rule-based research report.")
        self.store.save(state)
        return to_dict(state)

    def validate_research_report(self, task_id: str) -> dict[str, Any]:
        state = self._load_state(task_id)
        if isinstance(state, dict):
            return state
        result = evaluate_report_quality(state)
        state.status = "validated" if result["passed"] else "validation_failed"
        state.mark("report_validation", "Validated current research report.")
        self.store.save(state)
        return result

    def save_research_report(self, task_id: str) -> dict[str, Any]:
        state = self._load_state(task_id)
        if isinstance(state, dict):
            return state
        if state.report is None:
            return {"error": f"task_id {task_id} has no generated report to save"}
        path = self.store.save_report(task_id, report_to_markdown(state.report))
        state.report_path = path
        state.status = "report_saved"
        state.mark("report_saving", f"Saved report to {path}.")
        self.store.save(state)
        return {"task_id": task_id, "report_path": state.report_path, "state": to_dict(state)}

    def get_research_state(self, task_id: str) -> dict[str, Any]:
        state = self._load_state(task_id)
        return state if isinstance(state, dict) else to_dict(state)

    def _load_state(self, task_id: str) -> Any:
        state = self.store.load(task_id)
        return state if state is not None else {"error": f"task_id {task_id} does not exist"}
