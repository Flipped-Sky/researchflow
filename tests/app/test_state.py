from researchflow.app.planner import create_plan
from researchflow.app.schemas import SourceInsight, WorkflowState
from researchflow.app.state import ResearchStateStore, build_research_state_summary


def test_research_state_is_isolated_by_user_id(tmp_path):
    alice = ResearchStateStore(tmp_path, "alice")
    bob = ResearchStateStore(tmp_path, "bob")
    state = WorkflowState(task_id="task", topic="AI")

    alice.save(state)

    assert alice.load("task") is not None
    assert bob.load("task") is None
    assert alice.state_path("task") != bob.state_path("task")


def test_research_state_summary_is_rule_based():
    state = WorkflowState(task_id="task", topic="AI")
    state.research_plan = create_plan("AI")
    state.source_insights = [
        SourceInsight(
            source_url="https://example.com",
            title="Example",
            summary="summary",
            key_points=["point"],
            evidence=["evidence"],
        )
    ]
    state.report_path = "report.md"
    state.mark("source_insights", "Added source")

    summary = build_research_state_summary(state)

    assert "task_id: task" in summary
    assert "topic: AI" in summary
    assert "has_plan: True" in summary
    assert "source_insights_count: 1" in summary
    assert "source_evaluations_count: 0" in summary
    assert "report_path: report.md" in summary
    assert "source_insights" in summary
