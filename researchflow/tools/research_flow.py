"""Thin ResearchFlow application tools."""

from __future__ import annotations

from typing import Any

from researchflow.app.service import ResearchFlowService
from researchflow.runtime.session import SessionStore
from researchflow.tools.base import Tool, tool_parameters
from researchflow.tools.context import ToolContext
from researchflow.tools.schema import StringSchema, tool_parameters_schema


class _ResearchFlowTool(Tool):
    def __init__(self, ctx: ToolContext | None = None, service: ResearchFlowService | None = None):
        self.ctx = ctx
        self._service = service or ResearchFlowService(ctx.workspace, ctx.user_id)  # type: ignore[union-attr]

    @classmethod
    def create(cls, ctx: ToolContext) -> Tool:
        return cls(ctx=ctx)


@tool_parameters(tool_parameters_schema(message=StringSchema("Message to classify"), required=["message"]))
class RouteResearchIntentTool(_ResearchFlowTool):
    name = "route_research_intent"
    description = "Route a user message to a ResearchFlow intent."

    @property
    def read_only(self) -> bool:
        return True

    async def execute(self, message: str, **_: Any) -> dict[str, Any]:
        return self._service.route_research_intent(message)


@tool_parameters(tool_parameters_schema(topic=StringSchema("Research topic"), required=["topic"]))
class CreateResearchPlanTool(_ResearchFlowTool):
    name = "create_research_plan"
    description = "Create a ResearchFlow plan and persisted task state."

    async def execute(self, topic: str, **_: Any) -> dict[str, Any]:
        result = self._service.create_research_plan(topic)
        if self.ctx is not None and "task_id" in result:
            SessionStore(self.ctx.workspace, self.ctx.user_id, self.ctx.session_id).set_active_task_id(
                result["task_id"]
            )
        return result


@tool_parameters(
    tool_parameters_schema(
        task_id=StringSchema("ResearchFlow task ID"),
        source_url=StringSchema("Source URL"),
        title=StringSchema("Source title"),
        content=StringSchema("Fetched source content"),
        source_type=StringSchema("Source type"),
        required=["task_id", "source_url", "content"],
    )
)
class ExtractPageInsightsTool(_ResearchFlowTool):
    name = "extract_page_insights"
    description = "Extract one source insight from fetched content."

    async def execute(self, task_id: str, source_url: str, content: str, title: str = "", source_type: str = "web_page", **_: Any) -> dict[str, Any]:
        return self._service.extract_page_insights(task_id=task_id, source_url=source_url, title=title, content=content, source_type=source_type)


@tool_parameters(tool_parameters_schema(task_id=StringSchema("ResearchFlow task ID"), required=["task_id"]))
class EvaluateSourcesTool(_ResearchFlowTool):
    name = "evaluate_sources"
    description = "Evaluate currently extracted source insights."

    async def execute(self, task_id: str, **_: Any) -> dict[str, Any]:
        return self._service.evaluate_sources(task_id)


@tool_parameters(tool_parameters_schema(task_id=StringSchema("ResearchFlow task ID"), required=["task_id"]))
class GenerateResearchReportTool(_ResearchFlowTool):
    name = "generate_research_report"
    description = "Generate a report from current ResearchFlow state."

    async def execute(self, task_id: str, **_: Any) -> dict[str, Any]:
        return self._service.generate_research_report(task_id)


@tool_parameters(tool_parameters_schema(task_id=StringSchema("ResearchFlow task ID"), required=["task_id"]))
class ValidateResearchReportTool(_ResearchFlowTool):
    name = "validate_research_report"
    description = "Validate current ResearchFlow report."

    async def execute(self, task_id: str, **_: Any) -> dict[str, Any]:
        return self._service.validate_research_report(task_id)


@tool_parameters(tool_parameters_schema(task_id=StringSchema("ResearchFlow task ID"), required=["task_id"]))
class SaveResearchReportTool(_ResearchFlowTool):
    name = "save_research_report"
    description = "Save current ResearchFlow report as Markdown."

    async def execute(self, task_id: str, **_: Any) -> dict[str, Any]:
        return self._service.save_research_report(task_id)


@tool_parameters(tool_parameters_schema(task_id=StringSchema("ResearchFlow task ID"), required=["task_id"]))
class GetResearchStateTool(_ResearchFlowTool):
    name = "get_research_state"
    description = "Return ResearchFlow state and trace."

    @property
    def read_only(self) -> bool:
        return True

    async def execute(self, task_id: str, **_: Any) -> dict[str, Any]:
        return self._service.get_research_state(task_id)
