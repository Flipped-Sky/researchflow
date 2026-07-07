from researchflow.runtime.memory import DailyMemoryEntry, UserMemory
from researchflow.tools.context import ToolContext
from researchflow.tools.memory import MemoryGetTool, MemorySearchTool


async def test_memory_search_and_get_tools_read_daily_markdown(tmp_path):
    ctx = ToolContext(workspace=tmp_path, user_id="alice", session_id="s1")
    memory = UserMemory(tmp_path, "alice")
    appended = memory.append_daily_entries([
        DailyMemoryEntry(
            title="ResearchFlow retrieval design",
            content="- Hybrid search returns source path and line numbers.\n- memory_get expands the Markdown context.",
        )
    ], day="2026-06-01")

    search = await MemorySearchTool.create(ctx).execute(query="hybrid search line numbers")
    result = search["results"][0]
    loaded = await MemoryGetTool.create(ctx).execute(
        source_path=result["source_path"],
        from_line=max(appended[0]["start_line"] - 1, 1),
        lines=20,
    )

    assert result["score"] > 0
    assert "source_path" in result
    assert "memory_get expands" in loaded["content"]


async def test_memory_get_denies_other_user_memory(tmp_path):
    alice_ctx = ToolContext(workspace=tmp_path, user_id="alice", session_id="s1")
    bob_memory = UserMemory(tmp_path, "bob")
    appended = bob_memory.append_daily_entries([
        DailyMemoryEntry(title="Bob memory", content="- Private memory.")
    ], day="2026-06-01")

    result = await MemoryGetTool.create(alice_ctx).execute(
        source_path=appended[0]["absolute_path"],
        from_line=1,
        lines=5,
    )

    assert result["ok"] is False
    assert result["error_type"] == "PermissionDenied"
