"""
RAG Pipeline
============

LlamaIndex-based RAG pipeline.
- Ingests documents (PDF, TXT, MD) → chunks → embeds → indexes
- Retrieves top-K relevant chunks for a query

Storage layout::

    {KB_DIR}/{kb_name}/
    ├── raw/                    # Original uploaded files
    └── index/                  # LlamaIndex vector store (JSON)
        ├── docstore.json
        ├── index_store.json
        └── vector_store.json
"""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path
from typing import Any

from agent.config.settings import settings
from agent.services.embedding.client import get_embedding_client

logger = logging.getLogger(__name__)


def _get_kb_path(kb_name: str) -> Path:
    base = Path(settings.knowledge_base_dir)
    path = (base / kb_name).resolve()
    # Guard against path traversal
    if not str(path).startswith(str(base.resolve())):
        raise ValueError(f"Invalid KB name: {kb_name}")
    return path


class RAGPipeline:
    """
    Manages a single knowledge base: index, add documents, search.

    Usage::

        pipeline = RAGPipeline("telecom_docs")
        await pipeline.add_documents(["path/to/doc.pdf"])
        results = await pipeline.search("What is the cause of alarm X12?")
    """

    def __init__(self, kb_name: str) -> None:
        self.kb_name = kb_name
        self.kb_path = _get_kb_path(kb_name)
        self.index_path = self.kb_path / "index"
        self.raw_path = self.kb_path / "raw"
        self._index = None  # Lazy-loaded LlamaIndex VectorStoreIndex

    # ---- Indexing ----

    async def add_documents(
        self,
        file_paths: list[str],
        progress_cb: Any | None = None,
    ) -> dict[str, Any]:
        """
        Parse, chunk, embed and index the given files.

        Args:
            file_paths: Absolute or relative paths to files (.pdf, .txt, .md, etc.)
            progress_cb: Optional async callable(stage, message, percent)

        Returns:
            {"indexed": int, "skipped": int, "errors": list}
        """
        return await asyncio.get_event_loop().run_in_executor(
            None, self._add_documents_sync, file_paths, progress_cb
        )

    def _add_documents_sync(self, file_paths: list[str], progress_cb: Any) -> dict[str, Any]:
        try:
            from llama_index.core import (
                Settings as LISettings,
                SimpleDirectoryReader,
                StorageContext,
                VectorStoreIndex,
                load_index_from_storage,
            )
            from llama_index.core.node_parser import SentenceSplitter
        except ImportError as e:
            raise ImportError("Install llama-index-core: pip install llama-index-core") from e

        self.raw_path.mkdir(parents=True, exist_ok=True)
        self.index_path.mkdir(parents=True, exist_ok=True)

        # Configure LlamaIndex to use our embedding client
        LISettings.embed_model = _make_llama_embedding()
        LISettings.chunk_size = settings.rag_chunk_size
        LISettings.chunk_overlap = settings.rag_chunk_overlap
        LISettings.node_parser = SentenceSplitter(
            chunk_size=settings.rag_chunk_size,
            chunk_overlap=settings.rag_chunk_overlap,
        )

        # Load documents
        valid_paths = [p for p in file_paths if Path(p).exists()]
        if not valid_paths:
            return {"indexed": 0, "skipped": len(file_paths), "errors": ["No valid files found"]}

        reader = SimpleDirectoryReader(input_files=valid_paths)
        documents = reader.load_data()
        logger.info("Loaded %d documents from %d files", len(documents), len(valid_paths))

        # Build or update index
        if self.index_path.exists() and any(self.index_path.iterdir()):
            storage_ctx = StorageContext.from_defaults(persist_dir=str(self.index_path))
            index = load_index_from_storage(storage_ctx)
            for doc in documents:
                index.insert(doc)
        else:
            index = VectorStoreIndex.from_documents(documents, show_progress=True)

        index.storage_context.persist(persist_dir=str(self.index_path))
        self._index = index

        return {"indexed": len(documents), "skipped": len(file_paths) - len(valid_paths), "errors": []}

    # ---- Retrieval ----

    async def search(self, query: str, top_k: int | None = None) -> dict[str, Any]:
        """
        Retrieve top-K chunks relevant to query.

        Returns::

            {
                "query": str,
                "content": str,          # concatenated chunks
                "sources": [{"title", "content", "score", "page"}],
            }
        """
        k = top_k or settings.rag_top_k
        return await asyncio.get_event_loop().run_in_executor(
            None, self._search_sync, query, k
        )

    def _search_sync(self, query: str, top_k: int) -> dict[str, Any]:
        try:
            from llama_index.core import Settings as LISettings, StorageContext, load_index_from_storage
        except ImportError as e:
            raise ImportError("Install llama-index-core") from e

        if not self.index_path.exists() or not any(self.index_path.iterdir()):
            return {"query": query, "content": "No documents indexed yet.", "sources": []}

        LISettings.embed_model = _make_llama_embedding()

        storage_ctx = StorageContext.from_defaults(persist_dir=str(self.index_path))
        index = load_index_from_storage(storage_ctx)

        retriever = index.as_retriever(similarity_top_k=top_k)
        nodes = retriever.retrieve(query)

        sources = []
        content_parts = []
        for node in nodes:
            text = node.get_content()
            meta = node.metadata or {}
            sources.append({
                "title": meta.get("file_name", "unknown"),
                "content": text[:500],
                "score": round(node.score or 0.0, 4),
                "page": str(meta.get("page_label", "")),
            })
            content_parts.append(text)

        return {
            "query": query,
            "content": "\n\n".join(content_parts),
            "sources": sources,
        }

    # ---- Management ----

    def delete(self) -> None:
        import shutil
        if self.kb_path.exists():
            shutil.rmtree(self.kb_path)
            logger.info("Deleted knowledge base: %s", self.kb_name)

    def exists(self) -> bool:
        return self.index_path.exists() and any(self.index_path.iterdir())

    def list_files(self) -> list[str]:
        if not self.raw_path.exists():
            return []
        return [f.name for f in self.raw_path.iterdir() if f.is_file()]


def _make_llama_embedding():
    """Create a LlamaIndex-compatible embedding wrapper around our EmbeddingClient."""
    try:
        from llama_index.core.embeddings import BaseEmbedding
    except ImportError as e:
        raise ImportError("Install llama-index-core") from e

    client = get_embedding_client()

    class _Embedding(BaseEmbedding):
        def _get_query_embedding(self, query: str) -> list[float]:
            return asyncio.get_event_loop().run_until_complete(client.embed_single(query))

        def _get_text_embedding(self, text: str) -> list[float]:
            return asyncio.get_event_loop().run_until_complete(client.embed_single(text))

        async def _aget_query_embedding(self, query: str) -> list[float]:
            return await client.embed_single(query)

        async def _aget_text_embedding(self, text: str) -> list[float]:
            return await client.embed_single(text)

    return _Embedding(model_name=settings.embedding_model)


# ---- Registry ----

_pipelines: dict[str, RAGPipeline] = {}


def get_pipeline(kb_name: str) -> RAGPipeline:
    """Get or create a RAGPipeline for the given knowledge base."""
    if kb_name not in _pipelines:
        _pipelines[kb_name] = RAGPipeline(kb_name)
    return _pipelines[kb_name]


def list_knowledge_bases() -> list[str]:
    base = Path(settings.knowledge_base_dir)
    if not base.exists():
        return []
    return [d.name for d in base.iterdir() if d.is_dir()]
