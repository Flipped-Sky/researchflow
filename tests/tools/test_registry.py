from researchflow.tools.base import Tool, tool_parameters
from researchflow.tools.registry import ToolRegistry
from researchflow.tools.schema import StringSchema, tool_parameters_schema


@tool_parameters(tool_parameters_schema(text=StringSchema("text"), required=["text"]))
class UpperTool(Tool):
    name = "upper"
    description = "Uppercase text."

    async def execute(self, text: str):
        return {"text": text.upper()}


@tool_parameters(tool_parameters_schema(required=[]))
class ExplodingTool(Tool):
    name = "explode"
    description = "Raise an exception."

    async def execute(self):
        raise RuntimeError("boom")


async def test_registry_validates_and_executes_tool():
    registry = ToolRegistry()
    registry.register(UpperTool())

    result = await registry.execute("upper", {"text": "hello"})

    assert result["ok"] is True
    assert result["result"] == {"text": "HELLO"}
    assert registry.get_definitions()[0]["function"]["name"] == "upper"


async def test_registry_reports_invalid_params():
    registry = ToolRegistry()
    registry.register(UpperTool())

    result = await registry.execute("upper", {})

    assert result["ok"] is False
    assert result["error_type"] == "ValidationError"


async def test_registry_reports_missing_tool():
    result = await ToolRegistry().execute("missing", {})

    assert result["ok"] is False
    assert result["error_type"] == "ToolNotFound"


async def test_registry_reports_tool_exception():
    registry = ToolRegistry()
    registry.register(ExplodingTool())

    result = await registry.execute("explode", {})

    assert result["ok"] is False
    assert result["error_type"] == "ToolExecutionError"


async def test_registry_truncates_long_tool_result():
    registry = ToolRegistry()
    registry.register(UpperTool())

    result = await registry.execute("upper", {"text": "x" * 500}, max_result_chars=120)

    assert result["truncated"] is True
    assert result["details"]["original_length"] > 120
