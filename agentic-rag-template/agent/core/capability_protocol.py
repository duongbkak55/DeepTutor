"""
Capability Protocol  (Level 2)
================================

Capabilities are multi-step agent pipelines (e.g. RCA, KnowledgeQA).
Each capability receives an AgentContext and emits events into a StreamBus.

Example::

    class RCACapability(BaseCapability):
        manifest = CapabilityManifest(
            name="rca",
            description="Root Cause Analysis for network alarms.",
            stages=["context_gathering", "reasoning", "recommendation"],
            tools_used=["rag", "alarm_lookup"],
        )

        async def run(self, context: AgentContext, stream: StreamBus) -> None:
            async with stream.stage("context_gathering", source=self.name):
                ...
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from .context import AgentContext
from .stream_bus import StreamBus


@dataclass
class CapabilityManifest:
    name: str
    description: str
    stages: list[str] = field(default_factory=list)
    tools_used: list[str] = field(default_factory=list)
    cli_aliases: list[str] = field(default_factory=list)
    config_defaults: dict[str, Any] = field(default_factory=dict)


class BaseCapability(ABC):
    manifest: CapabilityManifest

    @abstractmethod
    async def run(self, context: AgentContext, stream: StreamBus) -> None:
        """Execute the full capability pipeline, emitting events to stream."""
        ...

    @property
    def name(self) -> str:
        return self.manifest.name

    @property
    def stages(self) -> list[str]:
        return self.manifest.stages
