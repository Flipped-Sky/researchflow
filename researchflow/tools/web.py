"""Minimal web search and fetch tools."""

from __future__ import annotations

import html
import re
from typing import Any
from urllib.parse import quote

import httpx

from researchflow.security.network import validate_url_target
from researchflow.tools.base import Tool, tool_parameters
from researchflow.tools.result import error_result
from researchflow.tools.schema import IntegerSchema, StringSchema, tool_parameters_schema


def _strip_tags(text: str) -> str:
    text = re.sub(r"<script[\s\S]*?</script>", "", text, flags=re.I)
    text = re.sub(r"<style[\s\S]*?</style>", "", text, flags=re.I)
    text = re.sub(r"<[^>]+>", "", text)
    return html.unescape(text)


@tool_parameters(
    tool_parameters_schema(
        query=StringSchema("Search query"),
        count=IntegerSchema("Number of results", minimum=1, maximum=10),
        required=["query"],
    )
)
class WebSearchTool(Tool):
    name = "web_search"
    description = "Search the web using DuckDuckGo's lightweight HTML endpoint."

    @property
    def read_only(self) -> bool:
        return True

    async def execute(self, query: str, count: int = 5, **_: Any) -> dict[str, Any]:
        url = f"https://duckduckgo.com/html/?q={quote(query)}"
        try:
            async with httpx.AsyncClient(timeout=20, follow_redirects=True) as client:
                response = await client.get(url, headers={"User-Agent": "ResearchFlow/0.1"})
                response.raise_for_status()
        except httpx.TimeoutException as exc:
            return error_result(
                error_type="TimeoutError",
                message=f"Web search timed out: {exc}",
                recoverable=True,
                suggested_action="Retry with a narrower query or try again later.",
                details={"query": query},
            )
        except Exception as exc:
            return error_result(
                error_type="WebSearchError",
                message=f"Web search failed: {exc}",
                recoverable=True,
                suggested_action="Retry with a different query.",
                details={"query": query, "exception": type(exc).__name__},
            )
        matches = re.findall(r'<a rel="nofollow" class="result__a" href="([^"]+)".*?>(.*?)</a>', response.text, re.S)
        results = [
            {"title": _strip_tags(title).strip(), "url": link}
            for link, title in matches[:count]
        ]
        return {"query": query, "results": results}


@tool_parameters(tool_parameters_schema(url=StringSchema("URL to fetch"), required=["url"]))
class WebFetchTool(Tool):
    name = "web_fetch"
    description = "Fetch a web page and return extracted text."

    @property
    def read_only(self) -> bool:
        return True

    async def execute(self, url: str, **_: Any) -> dict[str, Any]:
        ok, reason = validate_url_target(url)
        if not ok:
            return error_result(
                error_type="WebFetchError",
                message=reason,
                recoverable=True,
                suggested_action="Use a public http/https URL.",
                details={"url": url},
            )
        try:
            async with httpx.AsyncClient(timeout=30, follow_redirects=True) as client:
                response = await client.get(url, headers={"User-Agent": "ResearchFlow/0.1"})
                response.raise_for_status()
        except httpx.TimeoutException as exc:
            return error_result(
                error_type="TimeoutError",
                message=f"Web fetch timed out: {exc}",
                recoverable=True,
                suggested_action="Retry later or fetch a smaller page.",
                details={"url": url},
            )
        except Exception as exc:
            return error_result(
                error_type="WebFetchError",
                message=f"Web fetch failed: {exc}",
                recoverable=True,
                suggested_action="Try another URL or use web_search to find an alternative source.",
                details={"url": url, "exception": type(exc).__name__},
            )
        text = _strip_tags(response.text).strip()
        if len(text) > 20000:
            return error_result(
                error_type="ContentTooLong",
                message="Fetched content is too long for the MVP web_fetch tool.",
                recoverable=True,
                suggested_action="Fetch a smaller page or use a more specific source.",
                details={"url": url, "original_length": len(text)},
            )
        return {"url": url, "text": text}
