"""Tool registry."""

from __future__ import annotations

from typing import Any

from researchflow.tools.base import Tool
from researchflow.tools.result import error_result, is_tool_result, ok_result, truncate_tool_result


class ToolRegistry:
    def __init__(self):
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        self._tools[tool.name] = tool

    def get(self, name: str) -> Tool | None:
        return self._tools.get(name)

    def has(self, name: str) -> bool:
        return name in self._tools

    @property
    def tool_names(self) -> list[str]:
        return list(self._tools)

    def get_definitions(self) -> list[dict[str, Any]]:
        return [tool.to_schema() for tool in sorted(self._tools.values(), key=lambda item: item.name)]

    async def execute(
        self,
        name: str,
        params: dict[str, Any],
        *,
        max_result_chars: int | None = None,
    ) -> dict[str, Any]:
        tool = self.get(name)
        if tool is None:
            result = error_result(
                error_type="ToolNotFound",
                message=f"Tool '{name}' not found.",
                recoverable=True,
                suggested_action="Choose one of the available tools.",
                details={"available_tools": self.tool_names},
            )
            return truncate_tool_result(result, max_result_chars) if max_result_chars else result
        errors = tool.validate_params(params)
        if errors:
            result = error_result(
                error_type="ValidationError",
                message=f"Invalid parameters for tool '{name}'.",
                recoverable=True,
                suggested_action="Fix the tool arguments according to the schema and retry.",
                details={"issues": errors},
            )
            return truncate_tool_result(result, max_result_chars) if max_result_chars else result
        try:
            raw = await tool.execute(**params)
            result = raw if is_tool_result(raw) else ok_result(raw)
        except Exception as exc:
            result = error_result(
                error_type="ToolExecutionError",
                message=f"Error executing {name}: {exc}",
                recoverable=True,
                suggested_action="Inspect the error and try a safer or more specific tool call.",
                details={"exception": type(exc).__name__},
            )
        return truncate_tool_result(result, max_result_chars) if max_result_chars else result
