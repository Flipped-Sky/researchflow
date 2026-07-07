from researchflow.tools.registry import ToolRegistry
from researchflow.tools.web import WebFetchTool


async def test_web_fetch_blocks_local_targets_as_web_fetch_error():
    registry = ToolRegistry()
    registry.register(WebFetchTool())

    result = await registry.execute("web_fetch", {"url": "http://127.0.0.1"})

    assert result["ok"] is False
    assert result["error_type"] == "WebFetchError"
