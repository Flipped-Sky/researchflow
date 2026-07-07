from researchflow.runtime.memory import (
    DailyMemoryEntry,
    MemoryCandidate,
    SimpleMemoryExtractor,
    UserMemory,
)


def test_user_memory_is_isolated_by_user_id(tmp_path):
    alice = UserMemory(tmp_path, "alice")
    bob = UserMemory(tmp_path, "bob")

    alice.merge_candidates([
        MemoryCandidate(
            key="language",
            value="English",
            category="preference",
            confidence=0.9,
            reason="Explicit user preference.",
            source="explicit_user_request",
        )
    ])

    assert "language: English" in alice.summary()
    assert bob.summary() == "No saved long-term memory."
    assert alice.long_term_path != bob.long_term_path


async def test_simple_memory_extractor_finds_stable_preferences():
    extractor = SimpleMemoryExtractor()

    candidates = await extractor.extract(
        messages=[
            {
                "role": "user",
                "content": (
                    "Please use Chinese Markdown structured report with a comparison table, "
                    "limitations and risk analysis, at least 5 sources, and official sources."
                ),
            }
        ],
        summary="summary",
    )

    by_key = {candidate.key: candidate for candidate in candidates}
    assert by_key["language"].value == "Chinese"
    assert by_key["format"].value == "Markdown"
    assert by_key["include_comparison_table"].value == "true"
    assert by_key["include_limitations"].value == "true"
    assert by_key["min_sources"].value == "5"
    assert by_key["prefer_official_sources"].value == "true"
    assert by_key["report_style"].value == "structured"


def test_memory_candidates_merge_without_overwriting_lower_confidence(tmp_path):
    memory = UserMemory(tmp_path, "alice")
    memory.merge_candidates([
        MemoryCandidate(
            key="language",
            value="English",
            category="preference",
            confidence=0.9,
            reason="Explicit user preference.",
            source="explicit_user_request",
        )
    ])
    memory.merge_candidates([
        MemoryCandidate(
            key="language",
            value="Chinese",
            category="preference",
            confidence=0.6,
            reason="Weak inferred preference.",
            source="session_compaction",
        )
    ])

    content = memory.load_long_term()
    assert "language: English" in content
    assert "language: Chinese" not in content


def test_memory_filters_task_state_and_trace_content(tmp_path):
    memory = UserMemory(tmp_path, "alice")

    merged = memory.merge_candidates([
        MemoryCandidate(
            key="task_id",
            value="research_123",
            category="preference",
            confidence=0.9,
            reason="Contains task_id and trace.",
            source="session_compaction",
        ),
        MemoryCandidate(
            key="report_path",
            value="research_runs/research_123_report.md",
            category="research_preference",
            confidence=0.9,
            reason="Temporary report_path.",
            source="session_compaction",
        ),
    ])

    assert merged == []
    serialized = memory.load_long_term()
    assert "task_id" not in serialized
    assert "source_insights" not in serialized
    assert "report_path" not in serialized
    assert "trace" not in serialized


def test_daily_memory_is_markdown_indexed_and_searchable(tmp_path):
    memory = UserMemory(tmp_path, "alice")

    appended = memory.append_daily_entries([
        DailyMemoryEntry(
            title="ResearchFlow memory design",
            content="- Hybrid search should combine lexical and vector-style scores.\n- memory_get reads Markdown by lines.",
        )
    ], day="2026-06-01")
    results = memory.search("hybrid search markdown lines")
    loaded = memory.get(
        appended[0]["source_path"],
        from_line=appended[0]["start_line"],
        lines=20,
    )

    assert results
    assert results[0]["source_path"].endswith("daily\\2026-06-01.md") or results[0]["source_path"].endswith("daily/2026-06-01.md")
    assert "memory_get reads Markdown" in loaded["content"]
