from researchflow.app.router import ResearchIntent, route_intent


def test_routes_new_research_task_by_default():
    assert route_intent("Research agent workflows")["intent"] == ResearchIntent.NEW_RESEARCH_TASK


def test_routes_other_intents():
    assert route_intent("continue this")["intent"] == ResearchIntent.CONTINUE_RESEARCH_TASK
    assert route_intent("refine report")["intent"] == ResearchIntent.REFINE_REPORT
    assert route_intent("extract insights")["intent"] == ResearchIntent.SUMMARIZE_SOURCE
    assert route_intent("export report")["intent"] == ResearchIntent.EXPORT_REPORT
