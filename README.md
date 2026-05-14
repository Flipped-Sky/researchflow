# ResearchFlow Agent

ResearchFlow Agent is a standalone multi-source information research and report generation agent.

It is inspired by NanoBot's agent runtime design, but it is not a full NanoBot fork and not a fixed research pipeline. The project keeps only the runtime capabilities needed for ResearchFlow:

- LLM -> tool call -> tool result -> LLM loop
- Tool schema, registry, discovery, and execution
- OpenAI-compatible provider
- JSONL session history
- JSON user memory
- JSON ResearchFlow task state and trace
- Web, file, and ResearchFlow domain tools

## Relationship To NanoBot

NanoBot provided the reference architecture for tool schemas, tool registry, and the agent loop. ResearchFlow Agent keeps those ideas in a smaller codebase and removes unrelated NanoBot modules such as channels, WebUI, MCP, cron, shell tools, subagents, skills, commands, and multi-provider integrations.

## Why Not A Fixed Pipeline

ResearchFlow does not implement `run_pipeline`, `next_step`, or a custom workflow executor. The LLM decides the next action based on tool results:

```text
LLM -> tool call -> tool result -> LLM -> next tool call -> final answer
```

LLM reasoning appears in source selection, parameter construction, deciding whether sources are sufficient, deciding whether to revise a report, and deciding when to save.

## Tools

- `route_research_intent`
- `create_research_plan`
- `web_search`
- `web_fetch`
- `extract_page_insights`
- `evaluate_sources`
- `generate_research_report`
- `validate_research_report`
- `save_research_report`
- `get_research_state`
- `read_file`
- `write_file`
- `list_dir`

## Memory / Session / ResearchFlow State

These are intentionally separate:

- Session: `workspace/users/{user_id}/sessions/{session_id}/history.jsonl`
- Memory: `workspace/users/{user_id}/memory.json`
- ResearchFlow state: `workspace/users/{user_id}/research_runs/{task_id}.json`

All data is isolated under `workspace/users/{user_id}/`.

## Quick Start

```powershell
$env:OPENAI_API_KEY="..."
$env:MODEL_NAME="gpt-4o-mini"
python -m researchflow.cli.main run "Research AI agent workflow orchestration"
```

Interactive chat:

```powershell
python -m researchflow.cli.main chat
```

Inspect state:

```powershell
python -m researchflow.cli.main state research_xxxxx
```

## Tests

```powershell
pytest tests -v
```

## Current Limitations

- MVP report synthesis and evaluation are rule-based.
- Web search uses a simple DuckDuckGo HTML implementation.
- Only OpenAI-compatible chat providers are included.
- No WebUI, channels, MCP, cron, shell, subagent, or skills system.
- No vector database or automatic memory compaction.
