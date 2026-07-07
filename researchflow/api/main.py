"""FastAPI entrypoint for the ResearchFlow web workbench."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from researchflow.api.schemas import (
    ChatRequest,
    ChatResponse,
    MemoryGetRequest,
    MemorySearchRequest,
    UserScopedRequest,
)
from researchflow.app.schemas import to_dict
from researchflow.app.state import ResearchStateStore
from researchflow.config import RuntimeConfig, load_config
from researchflow.providers.factory import make_provider
from researchflow.runtime.loop import AgentLoop
from researchflow.runtime.memory import UserMemory
from researchflow.runtime.session import SessionStore


def create_app(config: RuntimeConfig | None = None) -> FastAPI:
    runtime_config = config or load_config()
    app = FastAPI(title="ResearchFlow Agent API")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/api/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/api/chat", response_model=ChatResponse)
    async def chat(request: ChatRequest) -> ChatResponse:
        loop = AgentLoop(config=runtime_config, provider=make_provider(runtime_config.provider))
        try:
            result = await loop.run(
                request.message,
                user_id=request.user_id,
                session_id=request.session_id,
            )
        except Exception as exc:  # pragma: no cover - exercised during manual web runs
            raise HTTPException(status_code=500, detail=str(exc)) from exc
        active_task_id = SessionStore(
            runtime_config.workspace,
            request.user_id,
            request.session_id,
        ).load_meta().get("active_task_id")
        return ChatResponse(
            answer=result.final_content,
            active_task_id=active_task_id,
            stop_reason=result.stop_reason,
        )

    @app.get("/api/tasks")
    async def list_tasks(user_id: str = Query(default="local")) -> list[dict[str, Any]]:
        root = _research_root(runtime_config.workspace, user_id)
        if not root.exists():
            return []
        tasks: list[dict[str, Any]] = []
        for path in sorted(root.glob("*.json"), key=lambda item: item.stat().st_mtime, reverse=True):
            state = ResearchStateStore(runtime_config.workspace, user_id).load(path.stem)
            if state is None:
                continue
            tasks.append(
                {
                    "task_id": state.task_id,
                    "topic": state.topic,
                    "status": state.status,
                    "current_step": state.current_step,
                    "updated_at": state.updated_at,
                    "source_count": len(state.source_insights),
                    "evaluation_count": len(state.source_evaluations),
                    "report_path": state.report_path,
                }
            )
        return tasks

    @app.get("/api/session")
    async def get_session(
        user_id: str = Query(default="local"),
        session_id: str = Query(default="web-default"),
        limit: int = Query(default=80, ge=1, le=300),
    ) -> dict[str, Any]:
        session = SessionStore(runtime_config.workspace, user_id, session_id)
        messages = []
        for item in session.load(limit=limit):
            role = item.get("role")
            content = item.get("content")
            if role not in {"user", "assistant"}:
                continue
            if item.get("tool_calls"):
                continue
            if not isinstance(content, str) or not content.strip():
                continue
            messages.append({"role": role, "content": content})
        return {"user_id": user_id, "session_id": session_id, "messages": messages}

    @app.get("/api/tasks/{task_id}")
    async def get_task(task_id: str, user_id: str = Query(default="local")) -> dict[str, Any]:
        state = ResearchStateStore(runtime_config.workspace, user_id).load(task_id)
        if state is None:
            raise HTTPException(status_code=404, detail=f"Task not found: {task_id}")
        return to_dict(state)

    @app.post("/api/tasks/{task_id}/activate")
    async def activate_task(task_id: str, request: UserScopedRequest) -> dict[str, str]:
        state = ResearchStateStore(runtime_config.workspace, request.user_id).load(task_id)
        if state is None:
            raise HTTPException(status_code=404, detail=f"Task not found: {task_id}")
        SessionStore(runtime_config.workspace, request.user_id, request.session_id).set_active_task_id(
            task_id
        )
        return {"task_id": task_id, "topic": state.topic, "message": "Active task switched."}

    @app.get("/api/tasks/{task_id}/report")
    async def get_report(task_id: str, user_id: str = Query(default="local")) -> dict[str, str | None]:
        store = ResearchStateStore(runtime_config.workspace, user_id)
        state = store.load(task_id)
        if state is None:
            raise HTTPException(status_code=404, detail=f"Task not found: {task_id}")
        path = store.report_path(task_id)
        content = path.read_text(encoding="utf-8") if path.exists() else ""
        return {"task_id": task_id, "content": content, "report_path": str(path) if path.exists() else None}

    @app.post("/api/memory/search")
    async def memory_search(request: MemorySearchRequest) -> dict[str, Any]:
        memory = UserMemory(runtime_config.workspace, request.user_id)
        return {"query": request.query, "results": memory.search(request.query, limit=request.limit)}

    @app.post("/api/memory/get")
    async def memory_get(request: MemoryGetRequest) -> dict[str, Any]:
        memory = UserMemory(runtime_config.workspace, request.user_id)
        try:
            return memory.get(request.source_path, from_line=request.from_line, lines=request.lines)
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    return app


def _research_root(workspace: Path, user_id: str) -> Path:
    return Path(workspace).resolve() / "users" / user_id / "research_runs"


app = create_app()
