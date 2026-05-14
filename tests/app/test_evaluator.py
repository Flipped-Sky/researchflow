from researchflow.app.evaluator import evaluate_report_quality
from researchflow.app.schemas import ResearchReport, SourceInsight, WorkflowState


def test_evaluator_flags_missing_report():
    state = WorkflowState(task_id="task", topic="AI")

    result = evaluate_report_quality(state)

    assert result["passed"] is False
    assert "No report has been generated." in result["issues"]


def test_evaluator_passes_basic_complete_report():
    state = WorkflowState(task_id="task", topic="AI")
    state.source_insights = [
        SourceInsight(
            source_url=f"https://example.com/{i}",
            title=f"Source {i}",
            summary="AI evidence",
            key_points=["AI evidence"],
            evidence=["AI evidence"],
        )
        for i in range(3)
    ]
    state.report = ResearchReport(
        title="Report",
        topic="AI",
        executive_summary="Summary",
        sections=[{"heading": "Findings", "content": "content"}],
        comparison_table=[{"source": "Source", "type": "web", "key_finding": "finding"}],
        limitations=["limited"],
        sources=[{"title": "Source", "source_url": "https://example.com"}],
    )

    assert evaluate_report_quality(state)["passed"] is True
