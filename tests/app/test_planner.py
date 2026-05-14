from researchflow.app.planner import create_plan


def test_create_plan():
    plan = create_plan("AI agent workflow orchestration")

    assert plan.research_questions
    assert "AI agent workflow orchestration" in plan.search_keywords
    assert "Comparison Table" in plan.expected_sections
