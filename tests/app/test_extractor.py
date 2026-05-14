from researchflow.app.extractor import extract_insight_from_content


def test_extract_insight_from_content():
    insight = extract_insight_from_content(
        source_url="https://example.com",
        title="Example",
        content="First finding. Second finding.",
    )

    assert insight.summary == "First finding Second finding"
    assert insight.evidence == ["First finding", "Second finding"]
