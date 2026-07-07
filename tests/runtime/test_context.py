from researchflow.app.schemas import WorkflowState
from researchflow.app.state import ResearchStateStore
from researchflow.runtime.context import build_messages
from researchflow.runtime.memory import UserMemory
from researchflow.runtime.session import SessionStore


def test_context_uses_session_summary_recent_messages_and_state_summary(tmp_path):
    session = SessionStore(tmp_path, "alice", "default")
    memory = UserMemory(tmp_path, "alice")
    memory.long_term_path.write_text("# Long-term Memory\n\n- language: English\n", encoding="utf-8")
    session.summary_path.write_text("Earlier conversation summary.", encoding="utf-8")
    for index in range(12):
        session.append({"role": "user", "content": f"recent {index}"})

    state_store = ResearchStateStore(tmp_path, "alice")
    state = WorkflowState(task_id="task-1", topic="AI agent workflows")
    state.mark("planning", "Created plan")
    state_store.save(state)
    session.set_active_task_id("task-1")

    messages = build_messages(user_input="continue", session=session, memory=memory)

    system = messages[0]["content"]
    assert "language: English" in system
    assert "Earlier conversation summary." in system
    assert "task_id: task-1" in system
    assert "has_plan: False" in system
    assert [message["content"] for message in messages[1:-1]][0] == "recent 2"
    assert messages[-1] == {"role": "user", "content": "continue"}
