"""
Knowledge QA Capability
========================

Deep knowledge retrieval + answer synthesis.
Use for: documentation search, policy Q&A, technical spec lookup.

Difference from chat:
- Always uses RAG (required, not optional)
- Answer is grounded strictly in retrieved docs (no hallucination)
- Citations are mandatory in the response
- Refuses to answer if no relevant context found
"""

from __future__ import annotations

from agent.core.capability_protocol import BaseCapability, CapabilityManifest
from agent.core.context import AgentContext
from agent.core.stream_bus import StreamBus
from agent.services.llm import client as llm


_SYSTEM_PROMPT = """You are a precise knowledge retrieval assistant.

Rules:
- Answer ONLY based on the provided context documents
- Always cite your sources (use [1], [2], etc. referencing the source titles)
- If the context doesn't contain enough information, say: "The available knowledge base does not contain sufficient information to answer this question."
- Do not add information from your general knowledge
- Be concise and factual"""

_PROMPT_TEMPLATE = """Answer the following question using ONLY the provided context.

## Question
{question}

## Context Documents
{context}

## Sources Available
{source_list}

Provide a precise answer with citations."""


class KnowledgeQACapability(BaseCapability):
    manifest = CapabilityManifest(
        name="knowledge_qa",
        description="Grounded Q&A strictly from knowledge base documents, with mandatory citations.",
        stages=["retrieval", "synthesis"],
        tools_used=["rag"],
        cli_aliases=["qa", "ask"],
        config_defaults={"require_sources": True},
    )

    async def run(self, context: AgentContext, stream: StreamBus) -> None:
        source = self.name

        # Stage 1: Retrieval (required)
        async with stream.stage("retrieval", source=source):
            await stream.thinking("Searching knowledge base...", source=source, stage="retrieval")

            if not context.knowledge_bases:
                await stream.error("No knowledge base specified. Please select a KB.", source=source)
                return

            from agent.services.rag.pipeline import get_pipeline

            all_chunks: list[str] = []
            all_sources: list[dict] = []

            for kb_name in context.knowledge_bases:
                pipeline = get_pipeline(kb_name)
                result = await pipeline.search(context.user_message, top_k=8)
                all_chunks.append(result["content"])
                all_sources.extend(result.get("sources", []))

            combined_context = "\n\n".join(all_chunks)

            if not combined_context.strip():
                await stream.content(
                    "The available knowledge base does not contain sufficient information to answer this question.",
                    source=source,
                    stage="retrieval",
                )
                return

            await stream.observation(f"Retrieved {len(all_sources)} source chunks.", source=source, stage="retrieval")

        # Stage 2: Synthesis
        async with stream.stage("synthesis", source=source):
            source_list = "\n".join(
                f"[{i+1}] {s['title']} (score: {s['score']})" for i, s in enumerate(all_sources)
            )

            prompt = _PROMPT_TEMPLATE.format(
                question=context.user_message,
                context=combined_context,
                source_list=source_list,
            )

            async for chunk in llm.stream(prompt=prompt, system_prompt=_SYSTEM_PROMPT):
                await stream.content(chunk, source=source, stage="synthesis")

        # Always emit sources
        if all_sources:
            await stream.sources(all_sources, source=source)
