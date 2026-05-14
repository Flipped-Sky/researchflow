"""Tool discovery."""

from __future__ import annotations

import importlib
import pkgutil
from typing import Any

from researchflow.tools.base import Tool
from researchflow.tools.registry import ToolRegistry

_SKIP = {"base", "schema", "registry", "loader", "context", "__init__"}


class ToolLoader:
    def __init__(self, package: Any = None):
        if package is None:
            import researchflow.tools as package
        self.package = package

    def discover(self) -> list[type[Tool]]:
        results: list[type[Tool]] = []
        seen: set[int] = set()
        for _importer, module_name, _ispkg in pkgutil.iter_modules(self.package.__path__):
            if module_name in _SKIP or module_name.startswith("_"):
                continue
            module = importlib.import_module(f".{module_name}", self.package.__name__)
            for attr_name in dir(module):
                attr = getattr(module, attr_name)
                if (
                    isinstance(attr, type)
                    and issubclass(attr, Tool)
                    and attr is not Tool
                    and not attr_name.startswith("_")
                    and not getattr(attr, "__abstractmethods__", None)
                    and id(attr) not in seen
                ):
                    seen.add(id(attr))
                    results.append(attr)
        return sorted(results, key=lambda cls: cls.__name__)

    def load(self, ctx: Any, registry: ToolRegistry) -> list[str]:
        names: list[str] = []
        for tool_cls in self.discover():
            tool = tool_cls.create(ctx)
            registry.register(tool)
            names.append(tool.name)
        return names
