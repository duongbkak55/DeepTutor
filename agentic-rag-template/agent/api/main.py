"""
FastAPI Application
===================

Entry point for the HTTP server.
Run with: uvicorn agent.api.main:app --reload
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from agent.config.settings import settings
from agent.api.routers import chat, knowledge

logging.basicConfig(
    level=logging.DEBUG if settings.debug else logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Warm up registries on startup
    from agent.runtime.registry.tool_registry import get_tool_registry
    from agent.runtime.registry.capability_registry import get_capability_registry

    tools = get_tool_registry()
    caps = get_capability_registry()
    logger.info("Tools loaded: %s", tools.list_tools())
    logger.info("Capabilities loaded: %s", caps.list_capabilities())
    yield


app = FastAPI(
    title="Agentic RAG API",
    description="Template for RAG + LLM + Agentic AI applications.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat.router, prefix="/api/v1")
app.include_router(knowledge.router, prefix="/api/v1")


@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}


@app.get("/api/v1/capabilities")
async def list_capabilities() -> list[dict]:
    from agent.runtime.registry.capability_registry import get_capability_registry
    return get_capability_registry().get_manifests()


@app.get("/api/v1/tools")
async def list_tools() -> list[str]:
    from agent.runtime.registry.tool_registry import get_tool_registry
    return get_tool_registry().list_tools()
