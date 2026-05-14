"""Report generation and Markdown serialization."""

from researchflow.app.planner import create_plan
from researchflow.app.schemas import ResearchReport, WorkflowState


def generate_report(state: WorkflowState) -> ResearchReport:
    plan = state.research_plan or create_plan(state.topic)
    sections = []
    for question in plan.research_questions:
        related = [
            insight.summary
            for insight in state.source_insights
            if any(term.lower() in insight.summary.lower() for term in question.split() if len(term) > 4)
        ]
        sections.append(
            {
                "heading": question,
                "content": related[0] if related else "More source evidence is needed to answer this fully.",
            }
        )
    return ResearchReport(
        title=f"Research Report: {state.topic}",
        topic=state.topic,
        executive_summary=f"This report summarizes {len(state.source_insights)} source insight(s) about {state.topic}.",
        sections=sections,
        comparison_table=[
            {
                "source": insight.title,
                "type": insight.source_type,
                "key_finding": insight.key_points[0] if insight.key_points else insight.summary,
            }
            for insight in state.source_insights
        ],
        limitations=[
            "Source collection is orchestrated by the LLM using available tools.",
            "MVP extraction and evaluation are rule-based.",
        ],
        sources=[{"title": insight.title, "source_url": insight.source_url} for insight in state.source_insights],
    )


def report_to_markdown(report: ResearchReport) -> str:
    lines = [f"# {report.title}", "", "## Executive Summary", report.executive_summary, ""]
    for section in report.sections:
        lines.extend([f"## {section['heading']}", section["content"], ""])
    lines.extend(["## Comparison Table", "| Source | Type | Key Finding |", "| --- | --- | --- |"])
    for row in report.comparison_table:
        lines.append(f"| {row['source']} | {row['type']} | {row['key_finding']} |")
    lines.extend(["", "## Limitations"])
    lines.extend(f"- {item}" for item in report.limitations)
    lines.extend(["", "## Sources"])
    lines.extend(f"- [{item['title']}]({item['source_url']})" for item in report.sources)
    return "\n".join(lines) + "\n"
