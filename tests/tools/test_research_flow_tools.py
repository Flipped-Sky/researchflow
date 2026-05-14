from researchflow.tools.context import ToolContext
from researchflow.tools.loader import ToolLoader
from researchflow.tools.research_flow import (
    CreateResearchPlanTool,
    EvaluateSourcesTool,
    ExtractPageInsightsTool,
    GenerateResearchReportTool,
    GetResearchStateTool,
    SaveResearchReportTool,
    ValidateResearchReportTool,
)
from researchflow.tools.registry import ToolRegistry


async def test_research_flow_tools_and_user_isolation(tmp_path):
    alice_ctx = ToolContext(workspace=tmp_path, user_id="alice", session_id="s1")
    bob_ctx = ToolContext(workspace=tmp_path, user_id="bob", session_id="s1")

    planned = await CreateResearchPlanTool.create(alice_ctx).execute(topic="AI agent workflows")
    task_id = planned["task_id"]

    bob_state = await GetResearchStateTool.create(bob_ctx).execute(task_id=task_id)
    assert "does not exist" in bob_state["error"]

    await ExtractPageInsightsTool.create(alice_ctx).execute(
        task_id=task_id,
        source_url="https://example.com",
        content="AI agent workflows need planning. They need evaluation.",
        title="Example",
    )
    evaluated = await EvaluateSourcesTool.create(alice_ctx).execute(task_id=task_id)
    assert evaluated["source_evaluations"]
    report_state = await GenerateResearchReportTool.create(alice_ctx).execute(task_id=task_id)
    assert report_state["report"]
    validation = await ValidateResearchReportTool.create(alice_ctx).execute(task_id=task_id)
    assert "passed" in validation
    saved = await SaveResearchReportTool.create(alice_ctx).execute(task_id=task_id)
    assert saved["report_path"].endswith("_report.md")


def test_tool_loader_discovers_research_flow_tools(tmp_path):
    ctx = ToolContext(workspace=tmp_path, user_id="alice", session_id="s1")
    registry = ToolRegistry()
    ToolLoader().load(ctx, registry)

    assert {
        "route_research_intent",
        "create_research_plan",
        "extract_page_insights",
        "evaluate_sources",
        "generate_research_report",
        "validate_research_report",
        "save_research_report",
        "get_research_state",
    }.issubset(set(registry.tool_names))
