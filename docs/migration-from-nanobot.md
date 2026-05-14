# Migration From NanoBot

ResearchFlow Agent references NanoBot's MIT-licensed design for:

- tool base classes and JSON schema patterns
- tool registry and tool execution
- LLM/tool-call runner loop
- OpenAI-compatible provider concept

The implementation is simplified for a standalone ResearchFlow product.

Not migrated:

- channels
- WebUI
- MCP
- shell tools
- cron
- heartbeat
- subagents
- image generation
- notebook tools
- skills
- command system
- complex templates
- multiple provider implementations

See `LICENSE` and `THIRD_PARTY_NOTICES.md` for attribution.
