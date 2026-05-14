"""ResearchFlow CLI."""

from __future__ import annotations

import asyncio

import typer

from researchflow.config import load_config
from researchflow.providers.factory import make_provider
from researchflow.runtime.loop import AgentLoop
from researchflow.runtime.session import SessionStore

app = typer.Typer()


@app.command()
def chat(user_id: str = "local", session_id: str = "default") -> None:
    """Start an interactive chat."""
    config = load_config()
    loop = AgentLoop(config=config, provider=make_provider(config.provider))
    typer.echo("ResearchFlow chat. Type 'exit' to quit.")
    while True:
        user_input = typer.prompt("You")
        if user_input.strip().lower() in {"exit", "quit"}:
            break
        result = asyncio.run(loop.run(user_input, user_id=user_id, session_id=session_id))
        typer.echo(result.final_content)


@app.command()
def run(topic: str, user_id: str = "local", session_id: str = "default") -> None:
    """Run one prompt through the agent."""
    config = load_config()
    loop = AgentLoop(config=config, provider=make_provider(config.provider))
    result = asyncio.run(loop.run(topic, user_id=user_id, session_id=session_id))
    typer.echo(result.final_content)


@app.command()
def state(task_id: str, user_id: str = "local") -> None:
    """Print saved ResearchFlow state."""
    config = load_config()
    path = config.workspace / "users" / user_id / "research_runs" / f"{task_id}.json"
    if not path.exists():
        typer.echo(f"State not found: {task_id}")
        raise typer.Exit(1)
    typer.echo(path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    app()
