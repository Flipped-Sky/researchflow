"""Message context builder."""

from __future__ import annotations

from researchflow.app.state import ResearchStateStore, build_research_state_summary
from researchflow.runtime.memory import UserMemory
from researchflow.runtime.session import SessionStore
from researchflow.utils.prompt_templates import load_template


def build_messages(
    *,
    user_input: str,
    session: SessionStore,
    memory: UserMemory,
) -> list[dict]:
    system = load_template("system.md") + "\n\n" + load_template("tool_policy.md")
    system += "\n\nUser memory:\n" + memory.summary()
    session_summary = session.load_summary().strip()
    if session_summary:
        system += "\n\nSession summary:\n" + session_summary

    meta = session.load_meta()
    active_task_id = meta.get("active_task_id")
    if active_task_id:
        state_store = ResearchStateStore(session.workspace, session.user_id)
        system += "\n\nActive ResearchFlow state summary:\n"
        system += build_research_state_summary(state_store.load(active_task_id))

    return [
        {"role": "system", "content": system},
        *_chat_history_messages(session.recent_messages()),
        {"role": "user", "content": user_input},
    ]


def _chat_history_messages(messages: list[dict]) -> list[dict]:
    history: list[dict] = []
    for message in messages:
        role = message.get("role")
        content = message.get("content")
        if role not in {"user", "assistant"}:
            continue
        if message.get("tool_calls"):
            continue
        if not isinstance(content, str) or not content.strip():
            continue
        history.append({"role": role, "content": content})
    return history
