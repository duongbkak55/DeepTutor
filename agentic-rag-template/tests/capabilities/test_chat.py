"""Tests for ChatCapability."""

import pytest
from unittest.mock import AsyncMock, patch

from agent.core.context import AgentContext
from agent.core.stream import StreamEventType
from agent.core.stream_bus import StreamBus
from agent.capabilities.chat import ChatCapability


@pytest.fixture
def context():
    return AgentContext(
        session_id="test-session",
        user_message="What is BGP?",
        active_capability="chat",
        language="en",
    )


@pytest.mark.asyncio
async def test_chat_streams_content(context):
    async def fake_stream(*args, **kwargs):
        for chunk in ["BGP ", "is ", "a routing protocol."]:
            yield chunk

    with patch("agent.capabilities.chat.llm.stream", side_effect=fake_stream):
        bus = StreamBus()
        cap = ChatCapability()

        collected = []
        import asyncio

        async def run():
            await cap.run(context, bus)
            await bus.close()

        task = asyncio.create_task(run())
        async for event in bus.subscribe():
            collected.append(event)
        await task

    content_events = [e for e in collected if e.type == StreamEventType.CONTENT]
    full_text = "".join(e.content for e in content_events)
    assert "BGP" in full_text


@pytest.mark.asyncio
async def test_chat_with_rag(context):
    context.knowledge_bases = ["test_kb"]

    async def fake_stream(*args, **kwargs):
        yield "Answer from context."

    fake_rag_result = {
        "content": "BGP stands for Border Gateway Protocol.",
        "sources": [{"title": "RFC4271.pdf", "content": "...", "score": 0.95, "page": "1"}],
    }

    with (
        patch("agent.capabilities.chat.llm.stream", side_effect=fake_stream),
        patch("agent.capabilities.chat.get_pipeline") as mock_get_pipeline,
    ):
        mock_pipeline = AsyncMock()
        mock_pipeline.search.return_value = fake_rag_result
        mock_get_pipeline.return_value = mock_pipeline

        bus = StreamBus()
        cap = ChatCapability()

        import asyncio
        collected = []

        async def run():
            await cap.run(context, bus)
            await bus.close()

        task = asyncio.create_task(run())
        async for event in bus.subscribe():
            collected.append(event)
        await task

    source_events = [e for e in collected if e.type == StreamEventType.SOURCES]
    assert len(source_events) == 1
    assert source_events[0].metadata["sources"][0]["title"] == "RFC4271.pdf"
