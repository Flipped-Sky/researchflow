# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

ResearchFlow Agent is an LLM-driven, multi-source research and report generation agent. The LLM (DeepSeek or any OpenAI-compatible API) decides which tools to call and in what order — there is **no fixed pipeline**. The architecture is derived from NanoBot's agent runtime but stripped down to only the tool/registry/loop layer.

## Commands

```bash
# Install with dev deps
pip install -e ".[dev,web]"

# Run tests
pytest tests -v

# Run a single test file
pytest tests/tools/test_registry.py -v

# Run a single test
pytest tests/tools/test_registry.py::test_register_and_get -v

# One-shot research
python -m researchflow.cli.main run "your research topic"

# Interactive chat
python -m researchflow.cli.main chat

# Start API server
uvicorn researchflow.api.main:app --reload

# Lint (ruff configured in pyproject.toml)
ruff check .
```

**Environment**: Copy `.env.example` → `.env`. Set `OPENAI_API_KEY`, `OPENAI_BASE_URL` (defaults to `https://api.openai.com/v1`), and `MODEL_NAME` (defaults to `deepseek-v4-pro`). Environment variables override `.env`.

## Architecture

### Layer stack (top to bottom)

```
cli (typer) / api (fastapi)
  → AgentLoop (orchestrator)
    → build_messages() — system prompt + memory + session summary + active task state
    → ToolLoader.load() — auto-discovers concrete Tool subclasses
    → AgentRunner — the LLM ↔ tool-call loop
      → LLMProvider.chat() — httpx POST to OpenAI-compatible endpoint
      → ToolRegistry.execute() — validates params against JSON Schema, executes, wraps errors
  → SessionStore — persists messages to JSONL, compacts when >30 uncompressed messages
  → UserMemory — Markdown + SQLite hybrid (hybrid search: 50% term overlap + 50% TF cosine)
  → ResearchStateStore — JSON persistence for ResearchFlow task state
```

### Key architectural conventions

- **All tool results use the unified result dict**: `{ok, result, error_type, message, recoverable, suggested_action, details, truncated}`. Every tool caller checks `ok` before using `result`. Use `ok_result()` and `error_result()` from `researchflow.tools.result`.
- **Tool auto-discovery**: `ToolLoader` uses `pkgutil.iter_modules` on `researchflow.tools` to find concrete `Tool` subclasses. New tools added as a module in `researchflow/tools/` are automatically registered — no import changes needed.
- **ToolContext injection**: Tools receive a frozen `ToolContext(workspace, user_id, session_id)` via `Tool.create(ctx)`. This is how tools know the current user's workspace, session, and identity.
- **ABCs with Simple + LLM variants**: `SessionSummarizer`, `MemoryExtractor`, `DailyMemoryExtractor` each have a deterministic `Simple*` implementation (used by tests and as defaults) and an `LLM*` variant that calls the provider. Tests use the Simple variants.
- **ResearchFlowService is the single app-layer facade**: All 8 research flow tools delegate to `ResearchFlowService`, which atomically loads state → validates → mutates → persists. No tool touches `ResearchStateStore` directly.
- **Three separate persistence domains**: Session (JSONL messages), Memory (Markdown + SQLite index), ResearchFlow state (JSON per task). All isolated under `workspace/users/{user_id}/`.
- **Prompts live in `researchflow/templates/`**: `system.md` (agent role) and `tool_policy.md` (suggested tool order) are loaded at runtime via `load_template()`.

### Tool execution flow

```
ToolRegistry.execute(name, params)
  1. Look up by name → error_result("ToolNotFound") if missing
  2. tool.validate_params(params) → error_result("ValidationError") if invalid
  3. tool.execute(**params) → catches all exceptions as error_result("ToolExecutionError")
  4. Wrap non-dict return values with ok_result()
  5. truncate_tool_result() if result exceeds max_tool_result_chars
```

### AgentRunner max-iteration handling

When `max_iterations` (default 8) is reached, the runner tries three fallbacks in order:
1. Scan tool results backward for an already-generated report
2. Ask the provider for a final answer (without tools)
3. Generate a progress summary listing tools used and failures

### When adding a new tool

1. Create a module in `researchflow/tools/` with a class extending `Tool`
2. Define `name`, `description`, and use `@tool_parameters(tool_parameters_schema(...))`
3. Implement `async execute(self, **kwargs) -> Any`
4. Return `ok_result(...)` or `error_result(...)` from execute
5. Override `create(cls, ctx: ToolContext)` if the tool needs workspace/session/user context
6. Override `read_only = True` if the tool has no side effects
