"""Top-level ResearchFlow Agent loop."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from researchflow.config import RuntimeConfig
from researchflow.providers.base import LLMProvider
from researchflow.runtime.context import build_messages
from researchflow.runtime.memory import UserMemory
from researchflow.runtime.runner import AgentRunResult, AgentRunner
from researchflow.runtime.session import SimpleSessionSummarizer, SessionStore
from researchflow.tools.context import ToolContext
from researchflow.tools.loader import ToolLoader
from researchflow.tools.registry import ToolRegistry


@dataclass
class AgentLoop:
    config: RuntimeConfig
    provider: LLMProvider

    def build_tools(self, *, user_id: str, session_id: str) -> ToolRegistry:
        registry = ToolRegistry()
        ctx = ToolContext(workspace=Path(self.config.workspace), user_id=user_id, session_id=session_id)
        ToolLoader().load(ctx, registry)
        return registry

    async def run(
        self,
        user_input: str,
        *,
        user_id: str = "local",
        session_id: str = "default",
    ) -> AgentRunResult:
        session = SessionStore(self.config.workspace, user_id, session_id)
        memory = UserMemory(self.config.workspace, user_id)
        await session.compact_if_needed(SimpleSessionSummarizer())
        messages = build_messages(user_input=user_input, session=session, memory=memory)
        tools = self.build_tools(user_id=user_id, session_id=session_id)
        result = await AgentRunner(self.provider).run(
            messages=messages,
            tools=tools,
            model=self.config.provider.model,
            max_iterations=self.config.max_iterations,
            max_tool_result_chars=self.config.max_tool_result_chars,
        )
        session.append({"role": "user", "content": user_input})
        for message in result.messages[len(messages):]:
            session.append(message)
        await session.flush_recent_to_daily_memory()
        await session.compact_if_needed(SimpleSessionSummarizer())
        return result
