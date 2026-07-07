"""Unified tool result helpers."""

from __future__ import annotations

import json
from typing import Any

ToolResult = dict[str, Any]


def ok_result(
    result: Any,
    *,
    message: str = "OK",
    truncated: bool = False,
    details: dict[str, Any] | None = None,
) -> ToolResult:
    return {
        "ok": True,
        "result": result,
        "error_type": None,
        "message": message,
        "recoverable": False,
        "suggested_action": None,
        "details": details,
        "truncated": truncated,
    }


def error_result(
    *,
    error_type: str,
    message: str,
    recoverable: bool = True,
    suggested_action: str | None = None,
    details: dict[str, Any] | None = None,
    truncated: bool = False,
) -> ToolResult:
    return {
        "ok": False,
        "result": None,
        "error_type": error_type,
        "message": message,
        "recoverable": recoverable,
        "suggested_action": suggested_action,
        "details": details,
        "truncated": truncated,
    }


def is_tool_result(value: Any) -> bool:
    return (
        isinstance(value, dict)
        and {"ok", "result", "error_type", "message", "recoverable", "suggested_action", "details", "truncated"}.issubset(value)
    )


def truncate_tool_result(tool_result: ToolResult, max_chars: int) -> ToolResult:
    encoded = json.dumps(tool_result, ensure_ascii=False)
    if max_chars <= 0 or len(encoded) <= max_chars:
        return tool_result
    original_length = len(encoded)
    truncated = dict(tool_result)
    result = truncated.get("result")
    result_text = json.dumps(result, ensure_ascii=False)
    truncated["result"] = result_text[: max(0, max_chars // 2)] + "\n...[truncated]"
    truncated["truncated"] = True
    details = dict(truncated.get("details") or {})
    details["original_length"] = original_length
    truncated["details"] = details
    return truncated
