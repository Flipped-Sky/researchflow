from researchflow.app.schemas import WorkflowState
from researchflow.app.state import ResearchStateStore


def test_research_state_is_isolated_by_user_id(tmp_path):
    alice = ResearchStateStore(tmp_path, "alice")
    bob = ResearchStateStore(tmp_path, "bob")
    state = WorkflowState(task_id="task", topic="AI")

    alice.save(state)

    assert alice.load("task") is not None
    assert bob.load("task") is None
    assert alice.state_path("task") != bob.state_path("task")
