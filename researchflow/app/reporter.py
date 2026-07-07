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
                "content": related[0] if related else "当前来源证据仍不足，需要继续补充资料后才能完整回答该问题。",
            }
        )
    return ResearchReport(
        title=f"{state.topic} 调研报告",
        topic=state.topic,
        executive_summary=f"本报告围绕“{state.topic}”整理了 {len(state.source_insights)} 个来源洞察，并基于现有资料形成阶段性分析。",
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
            "当前来源收集由模型根据可用工具动态推进，覆盖范围可能仍需继续扩展。",
            "当前版本的内容提取、来源评估和报告生成主要基于规则，复杂判断仍需要人工复核。",
        ],
        sources=[{"title": insight.title, "source_url": insight.source_url} for insight in state.source_insights],
    )


def report_to_markdown(report: ResearchReport) -> str:
    lines = [f"# {report.title}", "", "## 摘要", report.executive_summary, ""]
    for section in report.sections:
        lines.extend([f"## {section['heading']}", section["content"], ""])
    lines.extend(["## 来源对比表", "| 来源 | 类型 | 关键发现 |", "| --- | --- | --- |"])
    for row in report.comparison_table:
        lines.append(f"| {row['source']} | {row['type']} | {row['key_finding']} |")
    lines.extend(["", "## 局限性"])
    lines.extend(f"- {item}" for item in report.limitations)
    lines.extend(["", "## 来源列表"])
    lines.extend(f"- [{item['title']}]({item['source_url']})" for item in report.sources)
    return "\n".join(lines) + "\n"
