"""
Knowledge Base Router
=====================

CRUD for knowledge bases + document upload.
"""

from __future__ import annotations

import logging
import shutil
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile
from pydantic import BaseModel

from agent.config.settings import settings
from agent.services.rag.pipeline import RAGPipeline, get_pipeline, list_knowledge_bases

router = APIRouter(prefix="/knowledge", tags=["knowledge"])
logger = logging.getLogger(__name__)


class KBInfo(BaseModel):
    name: str
    exists: bool
    files: list[str]


class IndexResponse(BaseModel):
    kb_name: str
    indexed: int
    skipped: int
    errors: list[str]


@router.get("/", response_model=list[KBInfo])
async def list_kbs() -> list[KBInfo]:
    """List all knowledge bases."""
    names = list_knowledge_bases()
    return [
        KBInfo(
            name=name,
            exists=get_pipeline(name).exists(),
            files=get_pipeline(name).list_files(),
        )
        for name in names
    ]


@router.get("/{kb_name}", response_model=KBInfo)
async def get_kb(kb_name: str) -> KBInfo:
    pipeline = get_pipeline(kb_name)
    return KBInfo(name=kb_name, exists=pipeline.exists(), files=pipeline.list_files())


@router.post("/{kb_name}/upload", response_model=IndexResponse)
async def upload_and_index(kb_name: str, files: list[UploadFile] = File(...)) -> IndexResponse:
    """Upload files and index them into the knowledge base."""
    pipeline = get_pipeline(kb_name)
    raw_dir = pipeline.raw_path
    raw_dir.mkdir(parents=True, exist_ok=True)

    saved_paths: list[str] = []
    for upload in files:
        dest = raw_dir / (upload.filename or "upload")
        with open(dest, "wb") as f:
            shutil.copyfileobj(upload.file, f)
        saved_paths.append(str(dest))
        logger.info("Saved upload: %s → %s", upload.filename, dest)

    result = await pipeline.add_documents(saved_paths)
    return IndexResponse(kb_name=kb_name, **result)


@router.delete("/{kb_name}")
async def delete_kb(kb_name: str) -> dict:
    pipeline = get_pipeline(kb_name)
    if not pipeline.kb_path.exists():
        raise HTTPException(status_code=404, detail=f"KB '{kb_name}' not found")
    pipeline.delete()
    return {"deleted": kb_name}


@router.post("/{kb_name}/search")
async def search_kb(kb_name: str, query: str, top_k: int = 5) -> dict:
    """Direct search endpoint for testing retrieval."""
    pipeline = get_pipeline(kb_name)
    result = await pipeline.search(query, top_k=top_k)
    return result
