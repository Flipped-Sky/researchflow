"""Tool registry."""

from __future__ import annotations

from typing import Any

from researchflow.tools.base import Tool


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

    async def execute(self, name: str, params: dict[str, Any]) -> Any:
        tool = self.get(name)
        if tool is None:
            return {"error": f"Tool '{name}' not found", "available_tools": self.tool_names}
        errors = tool.validate_params(params)
        if errors:
            return {"error": f"Invalid parameters for tool '{name}'", "issues": errors}
        try:
            return await tool.execute(**params)
        except Exception as exc:
            return {"error": f"Error executing {name}: {exc}"}
