"""Tests for Orchestrator routing."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from agent.core.context import AgentContext
from agent.core.stream import StreamEventType
from agent.runtime.orchestrator import Orchestrator


@pytest.mark.asyncio
async def test_orchestrator_routes_to_capability():
    context = AgentContext(user_message="Hello", active_capability="chat")

    mock_cap = AsyncMock()
    mock_cap.name = "chat"
    mock_cap.manifest = MagicMock(cli_aliases=[])

    mock_registry = MagicMock()
    mock_registry.get.return_value = mock_cap
    mock_registry.list_capabilities.return_value = ["chat"]

    async def fake_run(ctx, bus):
        await bus.content("Hi there!", source="chat")

    mock_cap.run = fake_run

    with patch("agent.runtime.orchestrator.get_capability_registry", return_value=mock_registry):
        orchestrator = Orchestrator()
        events = []
        async for event in orchestrator.handle(context):
            events.append(event)

    content_events = [e for e in events if e.type == StreamEventType.CONTENT]
    assert any("Hi" in e.content for e in content_events)


@pytest.mark.asyncio
async def test_orchestrator_unknown_capability():
    context = AgentContext(user_message="Hello", active_capability="nonexistent")

    mock_registry = MagicMock()
    mock_registry.get.return_value = None
    mock_registry.list_capabilities.return_value = ["chat"]

    with patch("agent.runtime.orchestrator.get_capability_registry", return_value=mock_registry):
        orchestrator = Orchestrator()
        events = []
        async for event in orchestrator.handle(context):
            events.append(event)

    error_events = [e for e in events if e.type == StreamEventType.ERROR]
    assert len(error_events) == 1
    assert "nonexistent" in error_events[0].content
