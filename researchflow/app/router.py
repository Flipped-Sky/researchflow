"""Rule-based intent router."""

from enum import StrEnum


class ResearchIntent(StrEnum):
    NEW_RESEARCH_TASK = "NEW_RESEARCH_TASK"
    CONTINUE_RESEARCH_TASK = "CONTINUE_RESEARCH_TASK"
    REFINE_REPORT = "REFINE_REPORT"
    SUMMARIZE_SOURCE = "SUMMARIZE_SOURCE"
    EXPORT_REPORT = "EXPORT_REPORT"


def route_intent(message: str) -> dict[str, str]:
    text = message.lower()
    if any(word in text for word in ("export", "save report", "download", "write report")):
        intent = ResearchIntent.EXPORT_REPORT
    elif any(word in text for word in ("refine", "revise", "improve", "polish")):
        intent = ResearchIntent.REFINE_REPORT
    elif any(word in text for word in ("summarize this source", "summarise this source", "extract insights")):
        intent = ResearchIntent.SUMMARIZE_SOURCE
    elif any(word in text for word in ("continue", "resume", "keep going", "next step")):
        intent = ResearchIntent.CONTINUE_RESEARCH_TASK
    else:
        intent = ResearchIntent.NEW_RESEARCH_TASK
    return {"intent": intent.value, "reason": f"Rule-based route selected {intent.value}."}
