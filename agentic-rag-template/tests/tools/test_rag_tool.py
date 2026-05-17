"""Tests for RAGTool."""

import pytest
from unittest.mock import AsyncMock, patch

from agent.tools.rag_tool import RAGTool


@pytest.mark.asyncio
async def test_rag_tool_returns_content():
    fake_result = {
        "query": "BGP configuration",
        "content": "BGP (Border Gateway Protocol) is configured with...",
        "sources": [{"title": "bgp_guide.pdf", "content": "...", "score": 0.92, "page": "5"}],
    }

    with patch("agent.tools.rag_tool.get_pipeline") as mock_factory:
        mock_pipeline = AsyncMock()
        mock_pipeline.search.return_value = fake_result
        mock_factory.return_value = mock_pipeline

        tool = RAGTool()
        result = await tool.execute(query="BGP configuration", kb_name="telecom_kb")

    assert result.success is True
    assert "BGP" in result.content
    assert len(result.sources) == 1


@pytest.mark.asyncio
async def test_rag_tool_empty_result():
    with patch("agent.tools.rag_tool.get_pipeline") as mock_factory:
        mock_pipeline = AsyncMock()
        mock_pipeline.search.return_value = {"query": "xyz", "content": "", "sources": []}
        mock_factory.return_value = mock_pipeline

        tool = RAGTool()
        result = await tool.execute(query="xyz", kb_name="test_kb")

    assert result.success is False
