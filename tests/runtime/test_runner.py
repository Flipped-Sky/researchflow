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
        assert "hello" in messages[-1]["content"]
        return LLMResponse(content="final answer")


async def test_runner_executes_tool_call_then_returns_final_answer():
    registry = ToolRegistry()
    registry.register(EchoTool())

    result = await AgentRunner(MockProvider()).run(
        messages=[{"role": "user", "content": "echo hello"}],
        tools=registry,
    )

    assert result.final_content == "final answer"
    assert result.tools_used == ["echo"]
