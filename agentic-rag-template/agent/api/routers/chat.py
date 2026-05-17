"""
Chat & Stream Router
=====================

WebSocket endpoint for streaming responses.
REST endpoint for single-turn requests.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from pydantic import BaseModel

from agent.core.context import AgentContext
from agent.core.stream import StreamEventType
from agent.runtime.orchestrator import get_orchestrator

router = APIRouter(prefix="/chat", tags=["chat"])
logger = logging.getLogger(__name__)


class TurnRequest(BaseModel):
    message: str
    capability: str = "chat"
    session_id: str | None = None
    knowledge_bases: list[str] = []
    enabled_tools: list[str] | None = None
    language: str = "en"
    config: dict[str, Any] = {}
    metadata: dict[str, Any] = {}  # domain-specific data (alarms, topology, etc.)


class TurnResponse(BaseModel):
    session_id: str
    content: str
    sources: list[dict[str, Any]] = []
    metadata: dict[str, Any] = {}


@router.post("/", response_model=TurnResponse)
async def chat_turn(req: TurnRequest) -> TurnResponse:
    """Single-turn REST endpoint. Blocks until complete."""
    context = _build_context(req)
    orchestrator = get_orchestrator()

    content_parts: list[str] = []
    sources: list[dict] = []
    result_meta: dict = {}

    async for event in orchestrator.handle(context):
        if event.type == StreamEventType.CONTENT:
            content_parts.append(event.content)
        elif event.type == StreamEventType.SOURCES:
            sources = event.metadata.get("sources", [])
        elif event.type == StreamEventType.RESULT:
            result_meta = event.metadata

    return TurnResponse(
        session_id=context.session_id,
        content="".join(content_parts),
        sources=sources,
        metadata=result_meta,
    )


@router.websocket("/ws")
async def chat_websocket(ws: WebSocket) -> None:
    """
    WebSocket streaming endpoint.

    Client sends JSON: TurnRequest fields
    Server sends NDJSON: StreamEvent.to_dict() per line
    """
    await ws.accept()
    orchestrator = get_orchestrator()

    try:
        while True:
            data = await ws.receive_text()
            req = TurnRequest(**json.loads(data))
            context = _build_context(req)

            async for event in orchestrator.handle(context):
                await ws.send_text(json.dumps(event.to_dict(), ensure_ascii=False))

                if event.type == StreamEventType.DONE:
                    break

    except WebSocketDisconnect:
        logger.info("WebSocket disconnected")
    except Exception as exc:
        logger.error("WebSocket error: %s", exc)
        try:
            await ws.send_text(json.dumps({"type": "error", "content": str(exc)}))
        except Exception:
            pass


def _build_context(req: TurnRequest) -> AgentContext:
    return AgentContext(
        session_id=req.session_id or "",
        user_message=req.message,
        active_capability=req.capability,
        knowledge_bases=req.knowledge_bases,
        enabled_tools=req.enabled_tools,
        language=req.language,
        config_overrides=req.config,
        metadata=req.metadata,
    )
