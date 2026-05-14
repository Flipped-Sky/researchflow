"""Atomic insight extraction."""

from researchflow.app.schemas import SourceInsight


def extract_insight_from_content(
    *,
    source_url: str,
    title: str,
    content: str,
    source_type: str = "web_page",
) -> SourceInsight:
    sentences = [item.strip() for item in content.replace("\n", " ").split(".") if item.strip()]
    key_points = sentences[:5] or [content[:200]]
    return SourceInsight(
        source_url=source_url,
        title=title or source_url,
        summary=" ".join(key_points[:2])[:500],
        key_points=key_points,
        evidence=key_points[:3],
        source_type=source_type,
    )
