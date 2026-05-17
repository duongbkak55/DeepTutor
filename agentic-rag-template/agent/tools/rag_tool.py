"""
RAG Tool
========

LLM-callable tool that retrieves relevant context from a knowledge base.
"""

from __future__ import annotations

from typing import Any

from agent.core.tool_protocol import BaseTool, ToolDefinition, ToolParameter, ToolResult
from agent.services.rag.pipeline import get_pipeline


class RAGTool(BaseTool):
    def get_definition(self) -> ToolDefinition:
        return ToolDefinition(
            name="rag",
            description="Search the knowledge base for information relevant to the query.",
            parameters=[
                ToolParameter(name="query", type="string", description="Search query"),
                ToolParameter(name="kb_name", type="string", description="Knowledge base name", required=False),
                ToolParameter(name="top_k", type="integer", description="Number of results to retrieve", required=False, default=5),
            ],
        )

    async def execute(self, query: str, kb_name: str = "default", top_k: int = 5, **kwargs: Any) -> ToolResult:
        pipeline = get_pipeline(kb_name)
        result = await pipeline.search(query, top_k=top_k)

        if not result.get("content"):
            return ToolResult(content="No relevant information found.", success=False)

        return ToolResult(
            content=result["content"],
            sources=result.get("sources", []),
            metadata={"kb_name": kb_name, "query": query},
        )
