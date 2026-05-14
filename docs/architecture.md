# Architecture

ResearchFlow Agent contains a minimal runtime and a ResearchFlow application layer.

```text
User input
  -> AgentLoop
  -> Context builder
  -> AgentRunner
  -> Provider
  -> ToolRegistry
  -> Tool result
  -> Provider
  -> Final answer
```

The application layer exposes atomic tools. It does not orchestrate the overall workflow itself.
