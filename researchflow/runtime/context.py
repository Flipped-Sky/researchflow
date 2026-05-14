"""Message context builder."""

from __future__ import annotations

from researchflow.runtime.memory import UserMemory
from researchflow.utils.prompt_templates import load_template


def build_messages(
    *,
    user_input: str,
    history: list[dict],
    memory: UserMemory,
) -> list[dict]:
    system = load_template("system.md") + "\n\n" + load_template("tool_policy.md")
    system += "\n\nUser memory:\n" + memory.summary()
    return [{"role": "system", "content": system}, *history, {"role": "user", "content": user_input}]
