from researchflow.providers.base import LLMProvider, LLMResponse, ToolCallRequest
from researchflow.runtime.runner import AgentRunner
from researchflow.tools.base import Tool, tool_parameters
from researchflow.tools.registry import ToolRegistry
from researchflow.tools.schema import StringSchema, tool_parameters_schema


@tool_parameters(tool_parameters_schema(value=StringSchema("value"), required=["value"]))
class EchoTool(Tool):
    name = "echo"
    description = "Echo a value."

    async def execute(self, value: str):
        return {"echo": value}


class MockProvider(LLMProvider):
    def __init__(self):
        self.calls = 0

    async def chat(self, messages, tools, model=None):
        self.calls += 1
        if self.calls == 1:
            return LLMResponse(
                tool_calls=[ToolCallRequest(id="call_1", name="echo", arguments={"value": "hello"})],
                finish_reason="tool_calls",
            )
        assert messages[-1]["role"] == "tool"
        assert '"ok": true' in messages[-1]["content"]
        assert "hello" in messages[-1]["content"]
        return LLMResponse(content="final answer")


class LoopingProvider(LLMProvider):
    async def chat(self, messages, tools, model=None):
        return LLMResponse(
            tool_calls=[ToolCallRequest(id=f"call_{len(messages)}", name="echo", arguments={"value": "again"})],
            finish_reason="tool_calls",
        )


@tool_parameters(tool_parameters_schema(value=StringSchema("value"), required=["value"]))
class ReportTool(Tool):
    name = "generate_research_report"
    description = "Generate a report."

    async def execute(self, value: str):
        return {
            "report": {
                "title": "测试调研报告",
                "executive_summary": "这是摘要。",
                "sections": [{"heading": "发现", "content": "这是发现。"}],
                "comparison_table": [{"source": "S1", "type": "web", "key_finding": "结论"}],
                "limitations": ["需要更多来源。"],
                "sources": [{"title": "S1", "source_url": "https://example.com"}],
            }
        }


class ReportLoopingProvider(LLMProvider):
    async def chat(self, messages, tools, model=None):
        return LLMResponse(
            tool_calls=[
                ToolCallRequest(
                    id=f"call_{len(messages)}",
                    name="generate_research_report",
                    arguments={"value": "again"},
                )
            ],
            finish_reason="tool_calls",
        )


async def test_runner_executes_tool_call_then_returns_final_answer():
    registry = ToolRegistry()
    registry.register(EchoTool())

    result = await AgentRunner(MockProvider()).run(
        messages=[{"role": "user", "content": "echo hello"}],
        tools=registry,
    )

    assert result.final_content == "final answer"
    assert result.tools_used == ["echo"]


async def test_runner_stops_at_max_iterations():
    registry = ToolRegistry()
    registry.register(EchoTool())

    result = await AgentRunner(LoopingProvider()).run(
        messages=[{"role": "user", "content": "loop"}],
        tools=registry,
        max_iterations=2,
    )

    assert result.stop_reason == "max_iterations"
    assert "maximum tool-call limit" in result.final_content
    assert "Completed so far:" in result.final_content
    assert result.tools_used == ["echo", "echo"]


async def test_runner_returns_existing_report_at_max_iterations():
    registry = ToolRegistry()
    registry.register(ReportTool())

    result = await AgentRunner(ReportLoopingProvider()).run(
        messages=[{"role": "user", "content": "report"}],
        tools=registry,
        max_iterations=1,
    )

    assert result.stop_reason == "max_iterations"
    assert "# 测试调研报告" in result.final_content
    assert "## 摘要" in result.final_content
    assert "## 来源列表" in result.final_content
