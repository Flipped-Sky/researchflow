from researchflow.tools.context import ToolContext
from researchflow.tools.filesystem import ReadFileTool
from researchflow.tools.registry import ToolRegistry


async def test_filesystem_permission_denied_for_outside_path(tmp_path):
    registry = ToolRegistry()
    registry.register(ReadFileTool.create(ToolContext(tmp_path, "alice", "s1")))

    result = await registry.execute("read_file", {"path": str(tmp_path.parent / "outside.txt")})

    assert result["ok"] is False
    assert result["error_type"] == "PermissionDenied"
