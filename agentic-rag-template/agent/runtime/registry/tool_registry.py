from __future__ import annotations

import logging
from functools import lru_cache
from typing import Any

from agent.core.tool_protocol import BaseTool

logger = logging.getLogger(__name__)

# Register your tools here
_BUILTIN_TOOLS: list[type[BaseTool]] = []

try:
    from agent.tools.rag_tool import RAGTool
    _BUILTIN_TOOLS.append(RAGTool)
except Exception:
    pass

try:
    from agent.tools.web_search_tool import WebSearchTool
    _BUILTIN_TOOLS.append(WebSearchTool)
except Exception:
    pass


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, BaseTool] = {}

    def register(self, tool: BaseTool) -> None:
        self._tools[tool.name] = tool
        logger.debug("Registered tool: %s", tool.name)

    def load_builtins(self) -> None:
        for cls in _BUILTIN_TOOLS:
            try:
                tool = cls()
                if tool.name not in self._tools:
                    self.register(tool)
            except Exception:
                logger.warning("Failed to load tool %s", cls, exc_info=True)

    def get(self, name: str) -> BaseTool | None:
        return self._tools.get(name)

    def list_tools(self) -> list[str]:
        return list(self._tools.keys())

    def get_enabled(self, names: list[str]) -> list[BaseTool]:
        return [t for n in names if (t := self._tools.get(n))]

    def get_openai_schemas(self, names: list[str]) -> list[dict[str, Any]]:
        return [t.get_definition().to_openai_schema() for t in self.get_enabled(names)]


@lru_cache(maxsize=1)
def get_tool_registry() -> ToolRegistry:
    registry = ToolRegistry()
    registry.load_builtins()
    return registry
