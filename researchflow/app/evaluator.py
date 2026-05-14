"""Source and report quality evaluation."""

from __future__ import annotations

from typing import Any

from researchflow.app.schemas import ResearchReport, SourceEvaluation, SourceInsight, WorkflowState


def evaluate_source_insights(topic: str, insights: list[SourceInsight]) -> list[SourceEvaluation]:
    topic_terms = {term.lower() for term in topic.split() if len(term) > 3}
    evaluations: list[SourceEvaluation] = []
    for insight in insights:
        haystack = f"{insight.title} {insight.summary} {' '.join(insight.key_points)}".lower()
        evaluations.append(
            SourceEvaluation(
                source_url=insight.source_url,
                credibility="high" if insight.source_url.startswith("https://") else "medium",
                relevance="high" if any(term in haystack for term in topic_terms) else "medium",
                freshness="unknown",
                issues=[] if insight.evidence else ["No evidence snippets captured."],
            )
        )
    return evaluations


def evaluate_report_quality(
    state: WorkflowState,
    report: ResearchReport | None = None,
    *,
    minimum_sources: int = 3,
) -> dict[str, Any]:
    report = report or state.report
    if report is None:
        return {
            "passed": False,
            "issues": ["No report has been generated."],
            "repair_actions": ["Generate a report from the current ResearchFlow state."],
        }
    issues: list[str] = []
    repairs: list[str] = []
    if len(state.source_insights) < minimum_sources:
        issues.append(f"Only {len(state.source_insights)} source insight(s); expected at least {minimum_sources}.")
        repairs.append("Collect and extract insights from more sources.")
    if not report.comparison_table:
        issues.append("Comparison table is missing.")
        repairs.append("Add a comparison table.")
    if not report.limitations:
        issues.append("Limitations section is missing.")
        repairs.append("Add limitations and uncertainty.")
    if not report.sources or any(not source.get("source_url") for source in report.sources):
        issues.append("Source list is incomplete.")
        repairs.append("List every source URL used in the report.")
    return {"passed": not issues, "issues": issues, "repair_actions": repairs}
