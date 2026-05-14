"""JSON Schema helpers for tools."""

from __future__ import annotations

from typing import Any

from researchflow.tools.base import Schema


class StringSchema(Schema):
    def __init__(self, description: str = "", *, enum: list[str] | None = None, nullable: bool = False):
        self.description = description
        self.enum = enum
        self.nullable = nullable

    def to_json_schema(self) -> dict[str, Any]:
        out: dict[str, Any] = {"type": ["string", "null"] if self.nullable else "string"}
        if self.description:
            out["description"] = self.description
        if self.enum is not None:
            out["enum"] = self.enum
        return out


class IntegerSchema(Schema):
    def __init__(self, description: str = "", *, minimum: int | None = None, maximum: int | None = None, nullable: bool = False):
        self.description = description
        self.minimum = minimum
        self.maximum = maximum
        self.nullable = nullable

    def to_json_schema(self) -> dict[str, Any]:
        out: dict[str, Any] = {"type": ["integer", "null"] if self.nullable else "integer"}
        if self.description:
            out["description"] = self.description
        if self.minimum is not None:
            out["minimum"] = self.minimum
        if self.maximum is not None:
            out["maximum"] = self.maximum
        return out


class ArraySchema(Schema):
    def __init__(self, items: Any, *, description: str = ""):
        self.items = items
        self.description = description

    def to_json_schema(self) -> dict[str, Any]:
        out = {"type": "array", "items": Schema.fragment(self.items)}
        if self.description:
            out["description"] = self.description
        return out


def tool_parameters_schema(*, required: list[str] | None = None, **properties: Any) -> dict[str, Any]:
    return {
        "type": "object",
        "properties": {key: Schema.fragment(value) for key, value in properties.items()},
        "required": required or [],
    }
