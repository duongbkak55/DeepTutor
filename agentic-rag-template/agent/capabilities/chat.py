"""
Chat Capability
===============

Generic conversational capability with optional RAG augmentation.
This is the baseline capability — inherit or copy for your domain.
"""

from __future__ import annotations

from agent.core.capability_protocol import BaseCapability, CapabilityManifest
from agent.core.context import AgentContext
from agent.core.stream_bus import StreamBus
from agent.services.llm import client as llm


SYSTEM_PROMPT = """You are a helpful AI assistant.
When using retrieved context, cite your sources.
If you don't know something, say so clearly."""


class ChatCapability(BaseCapability):
    manifest = CapabilityManifest(
        name="chat",
        description="Multi-turn conversational assistant with optional RAG.",
        stages=["retrieval", "generation"],
        tools_used=["rag", "web_search"],
        cli_aliases=["c"],
    )

    async def run(self, context: AgentContext, stream: StreamBus) -> None:
        source = self.name
        rag_context = ""
        sources: list[dict] = []

        # Stage 1: RAG retrieval (if knowledge bases specified)
        if context.knowledge_bases:
            async with stream.stage("retrieval", source=source):
                await stream.thinking("Searching knowledge base...", source=source, stage="retrieval")
                from agent.services.rag.pipeline import get_pipeline

                all_sources: list[dict] = []
                all_chunks: list[str] = []
                for kb_name in context.knowledge_bases:
                    pipeline = get_pipeline(kb_name)
                    result = await pipeline.search(context.user_message)
                    all_chunks.append(result["content"])
                    all_sources.extend(result.get("sources", []))

                rag_context = "\n\n".join(all_chunks)
                sources = all_sources
                await stream.observation(f"Retrieved {len(sources)} relevant chunks.", source=source, stage="retrieval")

        # Stage 2: LLM generation
        async with stream.stage("generation", source=source):
            system = SYSTEM_PROMPT
            if rag_context:
                system += f"\n\n<context>\n{rag_context}\n</context>"

            full_response = ""
            async for chunk in llm.stream(
                prompt=context.user_message,
                system_prompt=system,
                history=context.conversation_history,
                **context.config_overrides,
            ):
                await stream.content(chunk, source=source, stage="generation")
                full_response += chunk

        # Emit sources if any
        if sources:
            await stream.sources(sources, source=source)
