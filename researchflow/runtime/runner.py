"""Minimal LLM/tool-call runner."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

from researchflow.providers.base import LLMProvider
from researchflow.tools.registry import ToolRegistry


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
                result = await tools.execute(
                    call.name,
                    call.arguments,
                    max_result_chars=max_tool_result_chars,
                )
                content = json.dumps(result, ensure_ascii=False)
                working.append({"role": "tool", "tool_call_id": call.id, "name": call.name, "content": content})
        message = {
            "ok": False,
            "result": None,
            "error_type": "MaxIterationsExceeded",
            "message": f"Reached max_iterations={max_iterations} before a final answer.",
            "recoverable": True,
            "suggested_action": "Stop calling tools and produce the best possible answer, or ask for clarification.",
            "details": {"max_iterations": max_iterations, "tools_used": tools_used},
            "truncated": False,
        }
        summary = self._report_from_tool_results(working)
        if not summary:
            summary = await self._final_answer_without_tools(working, model=model)
        if not summary:
            summary = self._max_iterations_summary(message, working)
        working.append({"role": "assistant", "content": summary})
        return AgentRunResult(
            summary,
            working,
            tools_used,
            stop_reason="max_iterations",
        )

    async def _final_answer_without_tools(
        self,
        messages: list[dict[str, Any]],
        *,
        model: str | None = None,
    ) -> str:
        prompt = (
            "已达到本轮最大工具调用次数。请不要再调用工具，直接基于当前已经获得的工具结果"
            "生成一份中文最终回答；如果已有足够调研信息，请输出结构化中文调研报告。"
        )
        try:
            response = await self.provider.chat(
                [*messages, {"role": "user", "content": prompt}],
                tools=[],
                model=model,
            )
        except Exception:
            return ""
        if response.tool_calls:
            return ""
        return response.content.strip()

    @staticmethod
    def _report_from_tool_results(messages: list[dict[str, Any]]) -> str:
        for item in reversed(messages):
            if item.get("role") != "tool":
                continue
            try:
                tool_result = json.loads(str(item.get("content") or "{}"))
            except json.JSONDecodeError:
                continue
            result = tool_result.get("result") if isinstance(tool_result, dict) else None
            if not isinstance(result, dict):
                continue
            report = result.get("report")
            if not isinstance(report, dict):
                state = result.get("state")
                report = state.get("report") if isinstance(state, dict) else None
            if isinstance(report, dict):
                return AgentRunner._render_report_markdown(report)
        return ""

    @staticmethod
    def _render_report_markdown(report: dict[str, Any]) -> str:
        title = report.get("title") or "调研报告"
        lines = [f"# {title}", "", "## 摘要", str(report.get("executive_summary") or ""), ""]
        for section in report.get("sections") or []:
            if not isinstance(section, dict):
                continue
            lines.extend([f"## {section.get('heading') or '分析'}", str(section.get("content") or ""), ""])
        comparison_table = report.get("comparison_table") or []
        if comparison_table:
            lines.extend(["## 来源对比表", "| 来源 | 类型 | 关键发现 |", "| --- | --- | --- |"])
            for row in comparison_table:
                if isinstance(row, dict):
                    lines.append(
                        f"| {row.get('source', '')} | {row.get('type', '')} | {row.get('key_finding', '')} |"
                    )
            lines.append("")
        limitations = report.get("limitations") or []
        if limitations:
            lines.append("## 局限性")
            lines.extend(f"- {item}" for item in limitations)
            lines.append("")
        sources = report.get("sources") or []
        if sources:
            lines.append("## 来源列表")
            for source in sources:
                if isinstance(source, dict):
                    lines.append(f"- [{source.get('title', '')}]({source.get('source_url', '')})")
        return "\n".join(lines).strip() + "\n"

    @staticmethod
    def _max_iterations_summary(message: dict[str, Any], messages: list[dict[str, Any]]) -> str:
        details = message.get("details") or {}
        tools_used = list(details.get("tools_used") or [])
        unique_tools = list(dict.fromkeys(tools_used))
        successful_tools: list[str] = []
        failed_tools: list[str] = []
        for item in messages:
            if item.get("role") != "tool":
                continue
            name = str(item.get("name") or "tool")
            try:
                result = json.loads(str(item.get("content") or "{}"))
            except json.JSONDecodeError:
                continue
            if result.get("ok") is False:
                failed_tools.append(f"{name}: {result.get('error_type') or 'ToolError'}")
            else:
                successful_tools.append(name)

        lines = [
            "I reached the maximum tool-call limit for this turn, so I am stopping here with a progress summary.",
            "",
            "Completed so far:",
        ]
        if unique_tools:
            for tool in unique_tools:
                count = tools_used.count(tool)
                suffix = f" x{count}" if count > 1 else ""
                lines.append(f"- {tool}{suffix}")
        else:
            lines.append("- No tools were completed before the limit was reached.")

        if failed_tools:
            lines.extend(["", "Tool issues observed:"])
            for failure in failed_tools[-5:]:
                lines.append(f"- {failure}")

        lines.extend(
            [
                "",
                "Suggested next step:",
                "- Ask me to continue from the current task state, generate the report from collected sources, or narrow the scope.",
            ]
        )
        if successful_tools:
            lines.append("- The completed tool results have already been saved into the session/task state where applicable.")
        return "\n".join(lines)
