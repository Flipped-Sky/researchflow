"""Rule-based research planner."""

from __future__ import annotations

import re

from researchflow.app.schemas import ResearchPlan

_STOPWORDS = {"a", "an", "and", "are", "for", "from", "in", "of", "on", "the", "to", "with"}


def _topic_terms(topic: str, limit: int = 6) -> list[str]:
    terms: list[str] = []
    for token in re.findall(r"[A-Za-z][A-Za-z0-9+#./-]{2,}|[\u4e00-\u9fff]{2,}", topic):
        if token.lower() in _STOPWORDS:
            continue
        if not any(term.lower() == token.lower() for term in terms):
            terms.append(token)
        if len(terms) >= limit:
            break
    return terms or [topic]


def create_plan(topic: str) -> ResearchPlan:
    terms = _topic_terms(topic)
    return ResearchPlan(
        topic=topic,
        research_questions=[
            f"What is the current state of {topic}?",
            f"What are the strongest opportunities and risks around {topic}?",
            f"How do major approaches or stakeholders compare for {topic}?",
            f"What evidence would change the conclusion about {topic}?",
        ],
        search_keywords=[topic, f"{topic} overview", f"{topic} comparison", f"{topic} risks", *terms],
        expected_sections=[
            "Executive Summary",
            "Background",
            "Key Findings",
            "Comparison Table",
            "Risks and Limitations",
            "Sources",
        ],
        success_criteria=[
            "Answers each research question explicitly.",
            "Uses at least three source insights.",
            "Includes a comparison table.",
            "States limitations and uncertainty.",
            "Lists source URLs used in the report.",
        ],
        suggested_source_types=[
            "official documentation",
            "primary research or reports",
            "credible news or analysis",
            "vendor or product pages",
        ],
    )
