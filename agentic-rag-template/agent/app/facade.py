"""
App Facade
==========

Stable Python SDK entry point.
Import this in notebooks, scripts, or downstream services.

Usage::

    from agent.app.facade import AgentApp, TurnRequest

    app = AgentApp()
    async for event in app.run("What caused alarm A12?", capability="rca", knowledge_bases=["telecom_kb"]):
        if event.type == "content":
            print(event.content, end="", flush=True)
"""

from __future__ import annotations

from typing import Any, AsyncIterator

from agent.core.context import AgentContext
from agent.core.stream import StreamEvent, StreamEventType
from agent.runtime.orchestrator import get_orchestrator
from agent.runtime.registry.capability_registry import get_capability_registry
from agent.runtime.registry.tool_registry import get_tool_registry


class AgentApp:
    """High-level SDK facade."""

    def __init__(self) -> None:
        self._orchestrator = get_orchestrator()
        self._capabilities = get_capability_registry()
        self._tools = get_tool_registry()

    async def run(
        self,
        message: str,
        capability: str = "chat",
        session_id: str | None = None,
        knowledge_bases: list[str] | None = None,
        enabled_tools: list[str] | None = None,
        language: str = "en",
        metadata: dict[str, Any] | None = None,
        config: dict[str, Any] | None = None,
    ) -> AsyncIterator[StreamEvent]:
        """Execute one turn and yield StreamEvents."""
        context = AgentContext(
            session_id=session_id or "",
            user_message=message,
            active_capability=capability,
            knowledge_bases=knowledge_bases or [],
            enabled_tools=enabled_tools,
            language=language,
            metadata=metadata or {},
            config_overrides=config or {},
        )
        async for event in self._orchestrator.handle(context):
            yield event

    async def run_to_text(self, message: str, **kwargs: Any) -> str:
        """Convenience: collect all CONTENT events into a single string."""
        parts: list[str] = []
        async for event in self.run(message, **kwargs):
            if event.type == StreamEventType.CONTENT:
                parts.append(event.content)
        return "".join(parts)

    def list_capabilities(self) -> list[str]:
        return self._capabilities.list_capabilities()

    def list_tools(self) -> list[str]:
        return self._tools.list_tools()
