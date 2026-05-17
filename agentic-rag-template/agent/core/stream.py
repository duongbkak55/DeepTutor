"""
Stream Event Protocol
=====================

Unified streaming event format used by all capabilities and tools.
Consumers (WebSocket, CLI, SDK) handle these events.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class StreamEventType(str, Enum):
    STAGE_START = "stage_start"
    STAGE_END = "stage_end"
    THINKING = "thinking"       # Internal reasoning (shown as loading)
    OBSERVATION = "observation" # Tool output summary
    CONTENT = "content"         # Main streamed text
    TOOL_CALL = "tool_call"
    TOOL_RESULT = "tool_result"
    PROGRESS = "progress"
    SOURCES = "sources"         # RAG citations
    RESULT = "result"           # Structured final result
    ERROR = "error"
    SESSION = "session"         # Session metadata
    DONE = "done"


@dataclass
class StreamEvent:
    type: StreamEventType
    source: str = ""            # Which capability/tool emitted this
    stage: str = ""             # Current pipeline stage
    content: str = ""           # Human-readable text payload
    metadata: dict[str, Any] = field(default_factory=dict)
    session_id: str = ""
    turn_id: str = ""
    seq: int = 0
    timestamp: float = field(default_factory=time.time)

    def to_dict(self) -> dict[str, Any]:
        return {
            "type": self.type.value,
            "source": self.source,
            "stage": self.stage,
            "content": self.content,
            "metadata": self.metadata,
            "session_id": self.session_id,
            "turn_id": self.turn_id,
            "seq": self.seq,
            "timestamp": self.timestamp,
        }
