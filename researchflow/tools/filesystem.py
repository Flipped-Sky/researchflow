"""Safe minimal filesystem tools."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from researchflow.tools.base import Tool, tool_parameters
from researchflow.tools.context import ToolContext
from researchflow.tools.result import error_result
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
            raise PermissionError("Path is outside workspace")
        return target


@tool_parameters(tool_parameters_schema(path=StringSchema("File path"), required=["path"]))
class ReadFileTool(_FsTool):
    name = "read_file"
    description = "Read a UTF-8 text file inside the workspace."

    @property
    def read_only(self) -> bool:
        return True

    async def execute(self, path: str, **_: Any) -> dict[str, Any]:
        try:
            target = self._resolve(path)
        except PermissionError as exc:
            return error_result(
                error_type="PermissionDenied",
                message=str(exc),
                recoverable=True,
                suggested_action="Use a path inside the workspace.",
                details={"path": path},
            )
        if not target.exists():
            return error_result(
                error_type="FileNotFound",
                message=f"File not found: {path}",
                recoverable=True,
                suggested_action="Check the path with list_dir or provide an existing file.",
                details={"path": path},
            )
        if not target.is_file():
            return error_result(
                error_type="InvalidPath",
                message=f"Path is not a file: {path}",
                recoverable=True,
                suggested_action="Provide a file path.",
                details={"path": path},
            )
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
        try:
            target = self._resolve(path)
        except PermissionError as exc:
            return error_result(
                error_type="PermissionDenied",
                message=str(exc),
                recoverable=True,
                suggested_action="Use a path inside the workspace.",
                details={"path": path},
            )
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
        try:
            target = self._resolve(path)
        except PermissionError as exc:
            return error_result(
                error_type="PermissionDenied",
                message=str(exc),
                recoverable=True,
                suggested_action="Use a path inside the workspace.",
                details={"path": path},
            )
        if not target.exists() or not target.is_dir():
            return error_result(
                error_type="FileNotFound",
                message=f"Directory not found: {path}",
                recoverable=True,
                suggested_action="Provide an existing workspace directory.",
                details={"path": path},
            )
        entries = []
        for item in sorted(target.iterdir(), key=lambda p: p.name)[:limit]:
            entries.append({"name": item.name, "type": "dir" if item.is_dir() else "file"})
        return {"path": str(target), "entries": entries}
