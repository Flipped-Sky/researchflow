from researchflow.runtime.session import SessionStore


def test_session_store_writes_under_user_session_path(tmp_path):
    store = SessionStore(tmp_path, "alice", "default")
    store.append({"role": "user", "content": "hello"})

    assert store.history_path == tmp_path / "users" / "alice" / "sessions" / "default" / "history.jsonl"
    assert store.load() == [{"role": "user", "content": "hello"}]
    assert store.meta_path.exists()
