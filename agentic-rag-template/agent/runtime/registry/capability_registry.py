from __future__ import annotations

import logging
from functools import lru_cache
from typing import Any

from agent.core.capability_protocol import BaseCapability

logger = logging.getLogger(__name__)

# Register your capabilities here — add new ones as you build them
_BUILTIN_CAPABILITIES: list[type[BaseCapability]] = []

try:
    from agent.capabilities.chat import ChatCapability
    _BUILTIN_CAPABILITIES.append(ChatCapability)
except Exception:
    pass

try:
    from agent.capabilities.rca import RCACapability
    _BUILTIN_CAPABILITIES.append(RCACapability)
except Exception:
    pass

try:
    from agent.capabilities.knowledge_qa import KnowledgeQACapability
    _BUILTIN_CAPABILITIES.append(KnowledgeQACapability)
except Exception:
    pass


class CapabilityRegistry:
    def __init__(self) -> None:
        self._capabilities: dict[str, BaseCapability] = {}

    def register(self, capability: BaseCapability) -> None:
        self._capabilities[capability.name] = capability
        logger.debug("Registered capability: %s", capability.name)

    def load_builtins(self) -> None:
        for cls in _BUILTIN_CAPABILITIES:
            try:
                cap = cls()
                if cap.name not in self._capabilities:
                    self.register(cap)
            except Exception:
                logger.warning("Failed to load capability %s", cls, exc_info=True)

    def get(self, name: str) -> BaseCapability | None:
        # Support aliases
        for cap in self._capabilities.values():
            if cap.name == name or name in (cap.manifest.cli_aliases or []):
                return cap
        return None

    def list_capabilities(self) -> list[str]:
        return list(self._capabilities.keys())

    def get_manifests(self) -> list[dict[str, Any]]:
        return [
            {
                "name": c.manifest.name,
                "description": c.manifest.description,
                "stages": c.manifest.stages,
                "tools_used": c.manifest.tools_used,
                "cli_aliases": c.manifest.cli_aliases,
            }
            for c in self._capabilities.values()
        ]


@lru_cache(maxsize=1)
def get_capability_registry() -> CapabilityRegistry:
    registry = CapabilityRegistry()
    registry.load_builtins()
    return registry
