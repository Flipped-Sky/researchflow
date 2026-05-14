"""Minimal LLM/tool-call runner."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

from researchflow.providers.base import LLMProvider
from researchflow.tools.registry import ToolRegistry
from researchflow.utils.helpers import truncate_text


@dataclass
class AgentRunResult:
    final_content: str
    messages: list[dict[str, Any]]
    tools_used: list[str] = field(default_factory=list)
    stop_reason: str = "stop"


class AgentRunner:
    def __init__(self, provider: LLMProvider):
        self.provider = provider

    async def run(
        self,
        *,
        messages: list[dict[str, Any]],
        tools: ToolRegistry,
        model: str | None = None,
        max_iterations: int = 8,
        max_tool_result_chars: int = 12000,
    ) -> AgentRunResult:
        working = list(messages)
        tools_used: list[str] = []
        for _ in range(max_iterations):
            response = await self.provider.chat(working, tools.get_definitions(), model=model)
            if not response.tool_calls:
                working.append({"role": "assistant", "content": response.content})
                return AgentRunResult(response.content, working, tools_used)
            assistant_tool_calls = []
            for call in response.tool_calls:
                assistant_tool_calls.append(
                    {
                        "id": call.id,
                        "type": "function",
                        "function": {"name": call.name, "arguments": json.dumps(call.arguments)},
                    }
                )
            working.append({"role": "assistant", "content": response.content, "tool_calls": assistant_tool_calls})
            for call in response.tool_calls:
                tools_used.append(call.name)
                result = await tools.execute(call.name, call.arguments)
                content = truncate_text(json.dumps(result, ensure_ascii=False), max_tool_result_chars)
                working.append({"role": "tool", "tool_call_id": call.id, "name": call.name, "content": content})
        return AgentRunResult("", working, tools_used, stop_reason="max_iterations")
