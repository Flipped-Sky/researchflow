# Memory And Session

Session, memory, and ResearchFlow task state are separate.

Session history is per conversation:

```text
workspace/users/{user_id}/sessions/{session_id}/history.jsonl
```

User memory is long-term preference storage:

```text
workspace/users/{user_id}/memory.json
```

ResearchFlow task state is per research task:

```text
workspace/users/{user_id}/research_runs/{task_id}.json
```
