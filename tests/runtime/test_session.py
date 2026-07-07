from researchflow.runtime.memory import UserMemory
from researchflow.runtime.session import SessionStore


def test_session_store_writes_under_user_session_path(tmp_path):
    store = SessionStore(tmp_path, "alice", "default")
    store.append({"role": "user", "content": "hello"})

    assert store.history_path == tmp_path / "users" / "alice" / "sessions" / "default" / "history.jsonl"
    assert store.summary_path == tmp_path / "users" / "alice" / "sessions" / "default" / "summary.md"
    assert store.load() == [{"role": "user", "content": "hello"}]
    assert store.meta_path.exists()


async def test_history_is_preserved_and_single_summary_is_created_after_threshold(tmp_path):
    store = SessionStore(tmp_path, "alice", "default")
    for index in range(31):
        store.append({"role": "user", "content": f"message {index}"})

    compacted = await store.compact_if_needed()

    assert compacted is True
    assert len(store.load()) == 31
    assert store.summary_path.exists()
    assert "message 0" in store.load_summary()
    assert "message 20" in store.load_summary()
    meta = store.load_meta()
    assert meta["summary_until_index"] == 21
    assert len(store.recent_messages()) == 10
    assert store.recent_messages()[0]["content"] == "message 21"


async def test_multiple_compactions_overwrite_single_summary(tmp_path):
    store = SessionStore(tmp_path, "alice", "default")
    for index in range(31):
        store.append({"role": "user", "content": f"first {index}"})
    await store.compact_if_needed()

    for index in range(31):
        store.append({"role": "assistant", "content": f"second {index}"})
    await store.compact_if_needed()

    summary = store.load_summary()
    assert "first 0" in summary
    assert "second 0" in summary
    assert not (store.root / "summary" / "versions").exists()
    assert store.load_meta()["summary_until_index"] == 52


async def test_compaction_writes_daily_memory_and_long_term_memory(tmp_path):
    store = SessionStore(tmp_path, "alice", "default")
    for index in range(31):
        content = f"message {index}"
        if index == 3:
            content = (
                "Please use Chinese Markdown structured report, at least 4 sources, "
                "with comparison table and limitations."
            )
        store.append({"role": "user", "content": content})

    await store.compact_if_needed()

    memory = UserMemory(tmp_path, "alice")
    long_term = memory.load_long_term()
    results = memory.search("Chinese Markdown comparison limitations")
    assert "language: Chinese" in long_term
    assert "format: Markdown" in long_term
    assert "min_sources: 4" in long_term
    assert "include_comparison_table: true" in long_term
    assert "include_limitations: true" in long_term
    assert results


async def test_compaction_memory_is_isolated_by_user_id(tmp_path):
    alice = SessionStore(tmp_path, "alice", "default")
    bob = SessionStore(tmp_path, "bob", "default")
    for index in range(31):
        content = "Please respond in English." if index == 0 else f"alice {index}"
        alice.append({"role": "user", "content": content})
        bob.append({"role": "user", "content": f"bob {index}"})

    await alice.compact_if_needed()

    assert "language: English" in UserMemory(tmp_path, "alice").load_long_term()
    assert UserMemory(tmp_path, "bob").load_long_term() == ""


async def test_compaction_does_not_store_research_state_fields_in_long_term_memory(tmp_path):
    store = SessionStore(tmp_path, "alice", "default")
    for index in range(31):
        content = f"message {index}"
        if index == 2:
            content = (
                "task_id research_123 source_insights source_evaluations report_path trace "
                "web_fetch failed report body temporary question"
            )
        store.append({"role": "user", "content": content})

    await store.compact_if_needed()

    serialized = UserMemory(tmp_path, "alice").load_long_term()
    assert "task_id" not in serialized
    assert "source_insights" not in serialized
    assert "source_evaluations" not in serialized
    assert "report_path" not in serialized
    assert "trace" not in serialized


async def test_turn_end_flushes_recent_messages_to_daily_memory(tmp_path):
    store = SessionStore(tmp_path, "alice", "default")
    store.append({"role": "user", "content": "Remember ResearchFlow uses memory_search and memory_get."})

    flushed = await store.flush_recent_to_daily_memory()

    assert flushed is True
    assert UserMemory(tmp_path, "alice").search("memory_search memory_get")
