"""Centralized Sentence Transformers embedding service using LangChain Embeddings interface."""

import asyncio
import logging
import os
from typing import TYPE_CHECKING, Any, Optional
from langchain_core.embeddings import Embeddings

from app.config.settings import settings
from app.utils.exceptions import ApiError

if TYPE_CHECKING:
    from sentence_transformers import SentenceTransformer

logger = logging.getLogger("studynest.ai.embeddings")

_model_instance: Optional[Any] = None
_model_name_loaded: Optional[str] = None


def is_embeddings_configured() -> bool:
    """Return True when a valid Sentence Transformers embedding model name is configured."""
    return bool(settings.EMBEDDING_MODEL and settings.EMBEDDING_MODEL.strip())


def get_sentence_transformer(model_name: Optional[str] = None) -> "SentenceTransformer":
    """Lazily import and cache SentenceTransformer (default: sentence-transformers/all-MiniLM-L6-v2, 384 dims)."""
    global _model_instance, _model_name_loaded
    target_model = model_name or settings.EMBEDDING_MODEL or "sentence-transformers/all-MiniLM-L6-v2"
    if _model_instance is None or _model_name_loaded != target_model:
        try:
            # Cap CPU threads on memory-constrained hosts like Render before importing torch
            os.environ.setdefault("OMP_NUM_THREADS", "2")
            os.environ.setdefault("MKL_NUM_THREADS", "2")
            os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
            from sentence_transformers import SentenceTransformer

            logger.info("[Embeddings] Loading SentenceTransformer model '%s'...", target_model)
            _model_instance = SentenceTransformer(target_model, device="cpu")
            _model_name_loaded = target_model
        except Exception as exc:
            logger.error("[Embeddings] Failed to load model '%s': %s", target_model, exc)
            raise ApiError(
                503,
                f"Failed to load Sentence Transformers embedding model '{target_model}': {exc}",
            ) from exc
    return _model_instance


class SentenceTransformerLangChainEmbeddings(Embeddings):
    """LangChain-compatible Sentence Transformers Embeddings adapter."""

    def __init__(self, model_name: Optional[str] = None) -> None:
        self.model_name = model_name or settings.EMBEDDING_MODEL or "sentence-transformers/all-MiniLM-L6-v2"

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Embed a list of documents synchronously into normalized 384-d float vectors."""
        if not texts:
            return []
        model = get_sentence_transformer(self.model_name)
        vectors = model.encode(
            texts,
            batch_size=32,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return [vec.tolist() for vec in vectors]

    def embed_query(self, text: str) -> list[float]:
        """Embed a single query string into a normalized 384-d float vector."""
        model = get_sentence_transformer(self.model_name)
        vector = model.encode(
            text,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return vector.tolist()

    async def aembed_documents(self, texts: list[str]) -> list[list[float]]:
        """Embed documents asynchronously off the event loop."""
        return await asyncio.to_thread(self.embed_documents, texts)

    async def aembed_query(self, text: str) -> list[float]:
        """Embed a single query asynchronously off the event loop."""
        return await asyncio.to_thread(self.embed_query, text)


def get_langchain_embeddings(
    model_name: Optional[str] = None,
) -> SentenceTransformerLangChainEmbeddings:
    """Return a LangChain Embeddings instance backed by Sentence Transformers."""
    return SentenceTransformerLangChainEmbeddings(model_name=model_name)


async def embed_documents_batched(
    texts: list[str],
    *,
    batch_size: int = 32,
) -> list[list[float]]:
    """Generate normalized document embeddings using all-MiniLM-L6-v2."""
    if not texts:
        return []
    client = get_langchain_embeddings()
    vectors: list[list[float]] = []
    try:
        for start in range(0, len(texts), batch_size):
            batch = texts[start : start + batch_size]
            batch_vectors = await client.aembed_documents(batch)
            vectors.extend(batch_vectors)
        return vectors
    except ApiError:
        raise
    except Exception as exc:
        logger.error("[Embeddings] Document embedding failed: %s", exc)
        raise ApiError(500, f"Failed to generate document embeddings: {exc}") from exc


async def embed_query(query: str) -> list[float]:
    """Generate a query embedding using the same Sentence Transformers model."""
    client = get_langchain_embeddings()
    try:
        return await client.aembed_query(query)
    except ApiError:
        raise
    except Exception as exc:
        logger.error("[Embeddings] Query embedding failed: %s", exc)
        raise ApiError(500, f"Failed to generate query embedding: {exc}") from exc
