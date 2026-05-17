"""
Orchestrator
============

Central router. All consumers (API, CLI, SDK) call orchestrator.handle().
Routes AgentContext to the correct capability, manages StreamBus lifecycle.
"""

from __future__ import annotations

import logging
import uuid
from typing import AsyncIterator

from agent.core.context import AgentContext
from agent.core.stream import StreamEvent, StreamEventType
from agent.core.stream_bus import StreamBus
from agent.runtime.registry.capability_registry import get_capability_registry

logger = logging.getLogger(__name__)


class Orchestrator:
    def __init__(self) -> None:
        self._registry = get_capability_registry()

    async def handle(self, context: AgentContext) -> AsyncIterator[StreamEvent]:
        """Execute one user turn, yielding streaming events."""
        if not context.session_id:
            context.session_id = str(uuid.uuid4())

        cap_name = context.active_capability or "chat"
        capability = self._registry.get(cap_name)

        bus = StreamBus()

        # Emit session info first
        yield StreamEvent(
            type=StreamEventType.SESSION,
            source="orchestrator",
            metadata={"session_id": context.session_id},
        )

        if capability is None:
            await bus.error(
                f"Unknown capability '{cap_name}'. Available: {self._registry.list_capabilities()}",
                source="orchestrator",
            )
            await bus.close()
            async for event in bus.subscribe():
                yield event
            return

        import asyncio

        async def _run() -> None:
            try:
                await capability.run(context, bus)
            except Exception as exc:
                logger.error("Capability '%s' failed: %s", cap_name, exc, exc_info=True)
                await bus.error(str(exc), source=cap_name)
            finally:
                await bus.emit(StreamEvent(type=StreamEventType.DONE, source=cap_name))
                await bus.close()

        task = asyncio.create_task(_run())

        async for event in bus.subscribe():
            yield event

        await task


_default_orchestrator: Orchestrator | None = None


def get_orchestrator() -> Orchestrator:
    global _default_orchestrator
    if _default_orchestrator is None:
        _default_orchestrator = Orchestrator()
    return _default_orchestrator
