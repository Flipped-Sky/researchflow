from researchflow.runtime.memory import UserMemory


def test_user_memory_is_isolated_by_user_id(tmp_path):
    alice = UserMemory(tmp_path, "alice")
    bob = UserMemory(tmp_path, "bob")

    alice.save({"language": "English", "min_sources": 3})

    assert "language: English" in alice.summary()
    assert bob.load() == {}
    assert alice.path != bob.path
