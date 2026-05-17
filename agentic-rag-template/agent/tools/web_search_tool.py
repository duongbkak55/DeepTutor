"""
Web Search Tool
===============

Stub implementation — plug in Tavily, Perplexity, or SerpAPI.
"""

from __future__ import annotations

import logging
from typing import Any

from agent.core.tool_protocol import BaseTool, ToolDefinition, ToolParameter, ToolResult
from agent.config.settings import settings

logger = logging.getLogger(__name__)


class WebSearchTool(BaseTool):
    def get_definition(self) -> ToolDefinition:
        return ToolDefinition(
            name="web_search",
            description="Search the internet for recent information not in the knowledge base.",
            parameters=[
                ToolParameter(name="query", type="string", description="Search query"),
                ToolParameter(name="num_results", type="integer", description="Number of results", required=False, default=5),
            ],
        )

    async def execute(self, query: str, num_results: int = 5, **kwargs: Any) -> ToolResult:
        if settings.web_search_provider == "tavily":
            return await self._search_tavily(query, num_results)
        logger.warning("No web search provider configured. Set WEB_SEARCH_PROVIDER and WEB_SEARCH_API_KEY.")
        return ToolResult(content="Web search not configured.", success=False)

    async def _search_tavily(self, query: str, num_results: int) -> ToolResult:
        try:
            from tavily import AsyncTavilyClient
        except ImportError:
            return ToolResult(content="Install tavily-python: pip install tavily-python", success=False)

        client = AsyncTavilyClient(api_key=settings.web_search_api_key)
        response = await client.search(query, max_results=num_results)

        results = response.get("results", [])
        content = "\n\n".join(f"**{r['title']}**\n{r['content']}" for r in results)
        sources = [{"title": r["title"], "content": r["content"][:300], "score": r.get("score", 0)} for r in results]

        return ToolResult(content=content, sources=sources, metadata={"query": query})
