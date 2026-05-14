from researchflow.app.reporter import generate_report, report_to_markdown
from researchflow.app.schemas import SourceInsight, WorkflowState


def test_reporter_generates_markdown():
    state = WorkflowState(task_id="task", topic="AI")
    state.source_insights = [
        SourceInsight(
            source_url="https://example.com",
            title="Example",
            summary="AI evidence",
            key_points=["AI evidence"],
            evidence=["AI evidence"],
        )
    ]

    report = generate_report(state)
    markdown = report_to_markdown(report)

    assert report.comparison_table
    assert "## Sources" in markdown
