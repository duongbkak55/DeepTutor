"""
Agent Context
=============

Single data object that flows through the orchestrator into every
capability and tool invocation. Replace / extend fields for your domain.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class Attachment:
    """A file or image attached to the user message."""

    type: str  # "image" | "file" | "pdf"
    url: str = ""
    base64: str = ""
    filename: str = ""
    mime_type: str = ""


@dataclass
class AgentContext:
    """
    Everything a capability or tool needs for a single user turn.

    Domain-specific fields (e.g. alarm_id, device_id for RCA) go in
    ``metadata`` or add them here directly for your project.
    """

    session_id: str = ""
    user_message: str = ""
    conversation_history: list[dict[str, Any]] = field(default_factory=list)

    # Which capability to invoke (e.g. "chat", "rca", "knowledge_qa")
    active_capability: str | None = None

    # Tool names enabled for this turn (None = default set, [] = disable all)
    enabled_tools: list[str] | None = None

    # Knowledge base names for RAG
    knowledge_bases: list[str] = field(default_factory=list)

    # Attached files/images
    attachments: list[Attachment] = field(default_factory=list)

    # Per-request config (e.g. temperature, max_tokens)
    config_overrides: dict[str, Any] = field(default_factory=dict)

    language: str = "en"

    # Catch-all for domain-specific extras (alarm data, network topology, etc.)
    metadata: dict[str, Any] = field(default_factory=dict)
