"""OpenAI-compatible chat provider."""

from __future__ import annotations

import json
import uuid
from typing import Any

import httpx

from researchflow.providers.base import LLMProvider, LLMResponse, ToolCallRequest


class OpenAICompatProvider(LLMProvider):
    def __init__(
        self,
        *,
        api_key: str,
        base_url: str,
        model: str,
        timeout: int = 60,
    ):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout

    async def chat(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
        model: str | None = None,
    ) -> LLMResponse:
        if not self.api_key:
            raise RuntimeError("OPENAI_API_KEY is required")
        payload: dict[str, Any] = {
            "model": model or self.model,
            "messages": messages,
            "tools": tools,
        }
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(f"{self.base_url}/chat/completions", headers=headers, json=payload)
            try:
                response.raise_for_status()
            except httpx.HTTPStatusError as exc:
                body = response.text[:1000]
                raise RuntimeError(
                    f"Provider request failed: {response.status_code} {response.reason_phrase}; {body}"
                ) from exc
        data = response.json()
        choice = data["choices"][0]
        message = choice.get("message", {})
        tool_calls: list[ToolCallRequest] = []
        for call in message.get("tool_calls") or []:
            fn = call.get("function") or {}
            raw_args = fn.get("arguments") or "{}"
            try:
                args = json.loads(raw_args) if isinstance(raw_args, str) else raw_args
            except json.JSONDecodeError:
                args = {}
            tool_calls.append(
                ToolCallRequest(
                    id=call.get("id") or f"call_{uuid.uuid4().hex}",
                    name=fn.get("name", ""),
                    arguments=args if isinstance(args, dict) else {},
                )
            )
        return LLMResponse(
            content=message.get("content") or "",
            tool_calls=tool_calls,
            finish_reason=choice.get("finish_reason") or "stop",
        )
