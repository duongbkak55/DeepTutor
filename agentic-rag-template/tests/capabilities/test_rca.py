"""Tests for RCACapability."""

import pytest
from unittest.mock import AsyncMock, patch

from agent.core.context import AgentContext
from agent.core.stream import StreamEventType
from agent.core.stream_bus import StreamBus
from agent.capabilities.rca import RCACapability


@pytest.fixture
def rca_context():
    return AgentContext(
        session_id="rca-test",
        user_message="Why is device R1 unreachable?",
        active_capability="rca",
        knowledge_bases=["telecom_kb"],
        metadata={
            "alarms": [
                {"id": "ALM-001", "severity": "CRITICAL", "message": "Link down on R1-eth0", "timestamp": "2024-01-15T10:30:00Z"},
                {"id": "ALM-002", "severity": "MAJOR", "message": "BGP session dropped with peer 10.0.0.1", "timestamp": "2024-01-15T10:31:00Z"},
            ]
        },
    )


@pytest.mark.asyncio
async def test_rca_pipeline_stages(rca_context):
    async def fake_stream(*args, **kwargs):
        yield "Root cause: Physical link failure on R1-eth0 caused BGP session drop."

    fake_rag = {"content": "Link failure causes BGP to drop.", "sources": []}

    with (
        patch("agent.capabilities.rca.llm.stream", side_effect=fake_stream),
        patch("agent.capabilities.rca.get_pipeline") as mock_pipeline_factory,
    ):
        mock_pipeline = AsyncMock()
        mock_pipeline.search.return_value = fake_rag
        mock_pipeline_factory.return_value = mock_pipeline

        bus = StreamBus()
        cap = RCACapability()

        import asyncio
        collected = []

        async def run():
            await cap.run(rca_context, bus)
            await bus.close()

        task = asyncio.create_task(run())
        async for event in bus.subscribe():
            collected.append(event)
        await task

    stage_starts = [e.stage for e in collected if e.type == StreamEventType.STAGE_START]
    assert "context_gathering" in stage_starts
    assert "reasoning" in stage_starts
    assert "recommendation" in stage_starts

    result_events = [e for e in collected if e.type == StreamEventType.RESULT]
    assert len(result_events) == 1
    assert result_events[0].metadata["alarm_count"] == 2
