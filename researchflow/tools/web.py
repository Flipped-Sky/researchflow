"""Minimal web search and fetch tools."""

from __future__ import annotations

import html
import re
from typing import Any
from urllib.parse import quote

import httpx

from researchflow.security.network import validate_url_target
from researchflow.tools.base import Tool, tool_parameters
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
        async with httpx.AsyncClient(timeout=20, follow_redirects=True) as client:
            response = await client.get(url, headers={"User-Agent": "ResearchFlow/0.1"})
            response.raise_for_status()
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
            return {"error": reason}
        async with httpx.AsyncClient(timeout=30, follow_redirects=True) as client:
            response = await client.get(url, headers={"User-Agent": "ResearchFlow/0.1"})
            response.raise_for_status()
        return {"url": url, "text": _strip_tags(response.text).strip()[:20000]}
