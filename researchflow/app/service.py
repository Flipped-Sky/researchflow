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
from researchflow.tools.result import error_result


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
        if not source_url or not content.strip():
            result = error_result(
                error_type="InsufficientInformation",
                message="source_url and non-empty content are required to extract insights.",
                recoverable=True,
                suggested_action="Fetch a source page first, then retry with its URL and content.",
                details={"task_id": task_id, "source_url": source_url},
            )
            self._trace_failure(task_id, "extract_page_insights", result)
            return result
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
        if not state.source_insights:
            result = error_result(
                error_type="InsufficientInformation",
                message="No source insights are available to evaluate.",
                recoverable=True,
                suggested_action="Collect sources and call extract_page_insights first.",
                details={"task_id": task_id},
            )
            self._trace_failure(task_id, "evaluate_sources", result)
            return result
        state.source_evaluations = evaluate_source_insights(state.topic, state.source_insights)
        state.status = "sources_evaluated"
        state.mark("source_evaluation", f"Evaluated {len(state.source_evaluations)} source(s).")
        self.store.save(state)
        return to_dict(state)

    def generate_research_report(self, task_id: str) -> dict[str, Any]:
        state = self._load_state(task_id)
        if isinstance(state, dict):
            return state
        if not state.source_insights:
            result = error_result(
                error_type="InsufficientInformation",
                message="No source insights are available to generate a report.",
                recoverable=True,
                suggested_action="Extract insights from at least one source before generating a report.",
                details={"task_id": task_id},
            )
            self._trace_failure(task_id, "generate_research_report", result)
            return result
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
        if not result["passed"]:
            failed = error_result(
                error_type="ReportValidationFailed",
                message="Research report failed validation.",
                recoverable=True,
                suggested_action="Use repair_actions to improve the report or collect more sources.",
                details=result,
            )
            state.trace.add(
                "tool_failure",
                failed["message"],
                tool="validate_research_report",
                status="failed",
                error_type=failed["error_type"],
            )
            self.store.save(state)
            return failed
        self.store.save(state)
        return result

    def save_research_report(self, task_id: str) -> dict[str, Any]:
        state = self._load_state(task_id)
        if isinstance(state, dict):
            return state
        if state.report is None:
            result = error_result(
                error_type="InsufficientInformation",
                message=f"task_id {task_id} has no generated report to save",
                recoverable=True,
                suggested_action="Call generate_research_report before saving.",
                details={"task_id": task_id},
            )
            self._trace_failure(task_id, "save_research_report", result)
            return result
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
        if not task_id or not task_id.startswith("research_"):
            result = error_result(
                error_type="InvalidTaskId",
                message=f"Invalid ResearchFlow task_id: {task_id}",
                recoverable=True,
                suggested_action="Use a task_id returned by create_research_plan.",
                details={"task_id": task_id},
            )
            self._trace_failure(task_id, "load_state", result)
            return result
        state = self.store.load(task_id)
        if state is not None:
            return state
        result = error_result(
            error_type="StateNotFound",
            message=f"task_id {task_id} does not exist",
            recoverable=True,
            suggested_action="Create a research plan first or provide an existing task_id.",
            details={"task_id": task_id},
        )
        self._trace_failure(task_id, "load_state", result)
        return result

    def _trace_failure(self, task_id: str, tool: str, result: dict[str, Any]) -> None:
        state = self.store.load(task_id) if task_id and task_id.startswith("research_") else None
        if state is None:
            return
        state.trace.add(
            "tool_failure",
            result["message"],
            tool=tool,
            status="failed",
            error_type=result["error_type"],
        )
        self.store.save(state)
