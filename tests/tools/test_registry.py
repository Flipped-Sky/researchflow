from researchflow.tools.base import Tool, tool_parameters
from researchflow.tools.registry import ToolRegistry
from researchflow.tools.schema import StringSchema, tool_parameters_schema


@tool_parameters(tool_parameters_schema(text=StringSchema("text"), required=["text"]))
class UpperTool(Tool):
    name = "upper"
    description = "Uppercase text."

    async def execute(self, text: str):
        return {"text": text.upper()}


async def test_registry_validates_and_executes_tool():
    registry = ToolRegistry()
    registry.register(UpperTool())

    result = await registry.execute("upper", {"text": "hello"})

    assert result == {"text": "HELLO"}
    assert registry.get_definitions()[0]["function"]["name"] == "upper"


async def test_registry_reports_invalid_params():
    registry = ToolRegistry()
    registry.register(UpperTool())

    result = await registry.execute("upper", {})

    assert "Invalid parameters" in result["error"]
