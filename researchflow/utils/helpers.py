"""Small shared helpers."""

from __future__ import annotations

import json
from typing import Any


def truncate_text(text: str, limit: int) -> str:
    if limit <= 0 or len(text) <= limit:
        return text
    return text[:limit] + f"\n...[truncated {len(text) - limit} chars]"


def json_dumps(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2)
