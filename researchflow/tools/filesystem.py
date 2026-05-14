"""Safe minimal filesystem tools."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from researchflow.tools.base import Tool, tool_parameters
from researchflow.tools.context import ToolContext
from researchflow.tools.schema import IntegerSchema, StringSchema, tool_parameters_schema


class _FsTool(Tool):
    def __init__(self, workspace: str | Path = "."):
        self.workspace = Path(workspace).resolve()

    @classmethod
    def create(cls, ctx: ToolContext) -> Tool:
        return cls(ctx.workspace)

    def _resolve(self, path: str) -> Path:
        target = (self.workspace / path).resolve() if not Path(path).is_absolute() else Path(path).resolve()
        if self.workspace not in target.parents and target != self.workspace:
            raise ValueError("Path is outside workspace")
        return target


@tool_parameters(tool_parameters_schema(path=StringSchema("File path"), required=["path"]))
class ReadFileTool(_FsTool):
    name = "read_file"
    description = "Read a UTF-8 text file inside the workspace."

    @property
    def read_only(self) -> bool:
        return True

    async def execute(self, path: str, **_: Any) -> dict[str, Any]:
        target = self._resolve(path)
        if not target.exists():
            return {"error": f"File not found: {path}"}
        return {"path": str(target), "content": target.read_text(encoding="utf-8")}


@tool_parameters(
    tool_parameters_schema(
        path=StringSchema("File path"),
        content=StringSchema("Content to write"),
        required=["path", "content"],
    )
)
class WriteFileTool(_FsTool):
    name = "write_file"
    description = "Write a UTF-8 text file inside the workspace."

    async def execute(self, path: str, content: str, **_: Any) -> dict[str, Any]:
        target = self._resolve(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        return {"path": str(target), "message": "File written"}


@tool_parameters(
    tool_parameters_schema(
        path=StringSchema("Directory path"),
        limit=IntegerSchema("Maximum entries", minimum=1, maximum=200),
    )
)
class ListDirTool(_FsTool):
    name = "list_dir"
    description = "List files in a workspace directory."

    @property
    def read_only(self) -> bool:
        return True

    async def execute(self, path: str = ".", limit: int = 50, **_: Any) -> dict[str, Any]:
        target = self._resolve(path)
        if not target.exists() or not target.is_dir():
            return {"error": f"Directory not found: {path}"}
        entries = []
        for item in sorted(target.iterdir(), key=lambda p: p.name)[:limit]:
            entries.append({"name": item.name, "type": "dir" if item.is_dir() else "file"})
        return {"path": str(target), "entries": entries}
