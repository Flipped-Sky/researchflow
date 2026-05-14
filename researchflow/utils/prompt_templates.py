"""Minimal prompt template loading."""

from __future__ import annotations

from importlib.resources import files


def load_template(name: str) -> str:
    return (files("researchflow.templates") / name).read_text(encoding="utf-8")
