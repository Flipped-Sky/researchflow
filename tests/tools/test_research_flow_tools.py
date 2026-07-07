from researchflow.tools.context import ToolContext
from researchflow.tools.loader import ToolLoader
from researchflow.runtime.session import SessionStore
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
    assert SessionStore(tmp_path, "alice", "s1").load_meta()["active_task_id"] == task_id

    bob_state = await GetResearchStateTool.create(bob_ctx).execute(task_id=task_id)
    assert bob_state["error_type"] == "StateNotFound"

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
    assert validation["error_type"] == "ReportValidationFailed"
    saved = await SaveResearchReportTool.create(alice_ctx).execute(task_id=task_id)
    assert saved["report_path"].endswith("_report.md")


async def test_research_flow_state_not_found_result(tmp_path):
    ctx = ToolContext(workspace=tmp_path, user_id="alice", session_id="s1")
    registry = ToolRegistry()
    registry.register(GetResearchStateTool.create(ctx))

    result = await registry.execute("get_research_state", {"task_id": "research_missing"})

    assert result["ok"] is False
    assert result["error_type"] == "StateNotFound"


async def test_research_flow_invalid_task_id_result(tmp_path):
    ctx = ToolContext(workspace=tmp_path, user_id="alice", session_id="s1")
    registry = ToolRegistry()
    registry.register(GetResearchStateTool.create(ctx))

    result = await registry.execute("get_research_state", {"task_id": "bad-id"})

    assert result["ok"] is False
    assert result["error_type"] == "InvalidTaskId"


async def test_research_flow_insufficient_information_writes_trace(tmp_path):
    ctx = ToolContext(workspace=tmp_path, user_id="alice", session_id="s1")
    planned = await CreateResearchPlanTool.create(ctx).execute(topic="AI agent workflows")
    task_id = planned["task_id"]

    result = await EvaluateSourcesTool.create(ctx).execute(task_id=task_id)
    state = await GetResearchStateTool.create(ctx).execute(task_id=task_id)

    assert result["error_type"] == "InsufficientInformation"
    last = state["trace"]["events"][-1]
    assert last["step"] == "tool_failure"
    assert last["data"]["status"] == "failed"
    assert last["data"]["error_type"] == "InsufficientInformation"


async def test_research_flow_report_validation_failed(tmp_path):
    ctx = ToolContext(workspace=tmp_path, user_id="alice", session_id="s1")
    planned = await CreateResearchPlanTool.create(ctx).execute(topic="AI agent workflows")
    task_id = planned["task_id"]
    await ExtractPageInsightsTool.create(ctx).execute(
        task_id=task_id,
        source_url="https://example.com",
        content="AI agent workflows need planning.",
        title="Example",
    )
    await GenerateResearchReportTool.create(ctx).execute(task_id=task_id)

    result = await ValidateResearchReportTool.create(ctx).execute(task_id=task_id)

    assert result["error_type"] == "ReportValidationFailed"


def test_tool_loader_discovers_research_flow_tools(tmp_path):
    ctx = ToolContext(workspace=tmp_path, user_id="alice", session_id="s1")
    registry = ToolRegistry()
    ToolLoader().load(ctx, registry)

    assert {
        "memory_search",
        "memory_get",
        "route_research_intent",
        "create_research_plan",
        "extract_page_insights",
        "evaluate_sources",
        "generate_research_report",
        "validate_research_report",
        "save_research_report",
        "get_research_state",
    }.issubset(set(registry.tool_names))
