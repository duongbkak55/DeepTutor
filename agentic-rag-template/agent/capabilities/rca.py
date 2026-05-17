"""
RCA Capability — Root Cause Analysis
=====================================

Multi-stage pipeline for analyzing alarms/incidents and identifying root causes.
Designed for telecom, network operations, and IT incident management.

Pipeline stages:
1. context_gathering  — pull alarm data + relevant KB docs
2. reasoning          — LLM analyzes patterns and correlates events
3. recommendation     — structured output: root cause + fix steps

Domain extension:
- Pass alarm data via context.metadata["alarms"]
- Pass device topology via context.metadata["topology"]
- Add a custom tool (e.g. AlarmLookupTool) to enrich context
"""

from __future__ import annotations

import json
from typing import Any

from agent.core.capability_protocol import BaseCapability, CapabilityManifest
from agent.core.context import AgentContext
from agent.core.stream_bus import StreamBus
from agent.services.llm import client as llm


_SYSTEM_PROMPT = """You are an expert network/system reliability engineer specializing in root cause analysis.

Your task is to:
1. Analyze the provided alarms, logs, and system context
2. Identify the most likely root cause
3. Explain the causal chain clearly
4. Provide concrete remediation steps

Be precise. Use technical terminology appropriate for the domain.
When evidence is insufficient, state what additional data is needed."""

_REASONING_PROMPT = """Based on the following context, perform root cause analysis:

## User Query
{user_message}

## Alarm / Incident Data
{alarm_data}

## Relevant Knowledge Base Context
{kb_context}

## Analysis Instructions
1. List observed symptoms
2. Identify probable root cause(s) with confidence level (High/Medium/Low)
3. Explain the causal chain
4. Recommend immediate actions and long-term fixes
5. List any assumptions or missing data

Respond in a structured format."""


class RCACapability(BaseCapability):
    manifest = CapabilityManifest(
        name="rca",
        description="Root Cause Analysis for network alarms, incidents, and system failures.",
        stages=["context_gathering", "reasoning", "recommendation"],
        tools_used=["rag"],
        cli_aliases=["analyze", "root-cause"],
        config_defaults={"confidence_threshold": 0.7},
    )

    async def run(self, context: AgentContext, stream: StreamBus) -> None:
        source = self.name

        # Stage 1: Gather context
        async with stream.stage("context_gathering", source=source):
            alarm_data = self._extract_alarm_data(context)
            kb_context = await self._gather_kb_context(context, stream)
            await stream.observation(
                f"Gathered {len(alarm_data)} alarm(s), {len(kb_context)} KB chunks.",
                source=source,
                stage="context_gathering",
            )

        # Stage 2: Reasoning
        async with stream.stage("reasoning", source=source):
            await stream.thinking("Analyzing patterns and correlating events...", source=source, stage="reasoning")

            prompt = _REASONING_PROMPT.format(
                user_message=context.user_message,
                alarm_data=json.dumps(alarm_data, ensure_ascii=False, indent=2) if alarm_data else "No alarm data provided.",
                kb_context=kb_context or "No relevant knowledge base context found.",
            )

            full_response = ""
            async for chunk in llm.stream(prompt=prompt, system_prompt=_SYSTEM_PROMPT, history=context.conversation_history):
                await stream.content(chunk, source=source, stage="reasoning")
                full_response += chunk

        # Stage 3: Structured result
        async with stream.stage("recommendation", source=source):
            await stream.result(
                {
                    "capability": "rca",
                    "query": context.user_message,
                    "alarm_count": len(alarm_data),
                    "analysis": full_response,
                },
                source=source,
            )

    def _extract_alarm_data(self, context: AgentContext) -> list[dict[str, Any]]:
        """
        Extract alarm/incident data from context.metadata.

        Expected format in context.metadata:
            {"alarms": [{"id": "...", "severity": "...", "message": "...", "timestamp": "..."}]}
        """
        return context.metadata.get("alarms", [])

    async def _gather_kb_context(self, context: AgentContext, stream: StreamBus) -> str:
        if not context.knowledge_bases:
            return ""

        from agent.services.rag.pipeline import get_pipeline

        chunks: list[str] = []
        for kb_name in context.knowledge_bases:
            pipeline = get_pipeline(kb_name)
            result = await pipeline.search(context.user_message)
            if result["content"]:
                chunks.append(result["content"])

        return "\n\n".join(chunks)
