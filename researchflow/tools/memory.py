"""Long-term retrievable memory tools."""

from __future__ import annotations

from typing import Any

from researchflow.runtime.memory import UserMemory
from researchflow.tools.base import Tool, tool_parameters
from researchflow.tools.context import ToolContext
from researchflow.tools.result import error_result
from researchflow.tools.schema import IntegerSchema, StringSchema, tool_parameters_schema


class _MemoryTool(Tool):
    def __init__(self, ctx: ToolContext | None = None):
        self.ctx = ctx

    @classmethod
    def create(cls, ctx: ToolContext) -> Tool:
        return cls(ctx=ctx)

    @property
    def read_only(self) -> bool:
        return True

    @property
    def memory(self) -> UserMemory:
        if self.ctx is None:
            raise RuntimeError("ToolContext is required")
        return UserMemory(self.ctx.workspace, self.ctx.user_id)


@tool_parameters(
    tool_parameters_schema(
        query=StringSchema("Search query for daily memory"),
        limit=IntegerSchema("Maximum number of results", minimum=1, maximum=20),
        required=["query"],
    )
)
class MemorySearchTool(_MemoryTool):
    name = "memory_search"
    description = "Search the user's daily memory with lightweight hybrid lexical and vector-style scoring."

    async def execute(self, query: str, limit: int = 5, **_: Any) -> dict[str, Any]:
        return {
            "query": query,
            "results": self.memory.search(query, limit=limit),
        }


@tool_parameters(
    tool_parameters_schema(
        source_path=StringSchema("Memory source path returned by memory_search"),
        from_line=IntegerSchema("Starting line number", minimum=1),
        lines=IntegerSchema("Number of lines to read", minimum=1, maximum=200),
        required=["source_path", "from_line"],
    )
)
class MemoryGetTool(_MemoryTool):
    name = "memory_get"
    description = "Read full context from a daily memory Markdown source file by line range."

    async def execute(self, source_path: str, from_line: int, lines: int = 40, **_: Any) -> dict[str, Any]:
        try:
            return self.memory.get(source_path, from_line=from_line, lines=lines)
        except PermissionError as exc:
            return error_result(
                error_type="PermissionDenied",
                message=str(exc),
                recoverable=True,
                suggested_action="Use a source_path returned by memory_search for the current user.",
            )
        except FileNotFoundError:
            return error_result(
                error_type="FileNotFound",
                message=f"Memory source file not found: {source_path}",
                recoverable=True,
                suggested_action="Call memory_search again and use one of its returned source_path values.",
            )
