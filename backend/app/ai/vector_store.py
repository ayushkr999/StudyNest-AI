"""Centralized Pinecone vector database service for StudyNest AI RAG."""

import asyncio
import logging
import re
import time
from typing import Any, Optional
from pinecone import (
    ForbiddenException,
    NotFoundException,
    Pinecone,
    PineconeApiException,
    PineconeConnectionError,
    PineconeException,
    PineconeTimeoutError,
    RateLimitException,
    ServerlessSpec,
    UnauthorizedException,
)

from app.core.config import settings
from app.utils.exceptions import ApiError

logger = logging.getLogger("studynest.ai.vector_store")

_pinecone_client: Optional[Pinecone] = None
_pinecone_key: Optional[str] = None
_verified_indexes: dict[str, str] = {}  # index_name -> host


def is_pinecone_configured() -> bool:
    """Return True if a non-empty PINECONE_API_KEY is configured."""
    return bool(settings.PINECONE_API_KEY and settings.PINECONE_API_KEY.strip())


def _sanitize_pinecone_error(raw: str) -> str:
    """Redact potential Pinecone API keys from error messages."""
    sanitized = re.sub(r"pcsk_[A-Za-z0-9_-]+", "[REDACTED_KEY]", raw or "")
    return sanitized


def map_pinecone_exception(exc: Exception) -> ApiError:
    """Map Pinecone SDK exceptions into clean ApiError responses."""
    if isinstance(exc, ApiError):
        return exc

    msg = _sanitize_pinecone_error(str(exc))
    low = msg.lower()

    if isinstance(exc, (UnauthorizedException, ForbiddenException)) or "unauthorized" in low or "invalid api key" in low:
        return ApiError(503, "Pinecone authentication failed. Please verify PINECONE_API_KEY.")

    if isinstance(exc, RateLimitException) or "429" in low or "rate limit" in low:
        return ApiError(429, "Pinecone rate limit reached. Please try again shortly.")

    if isinstance(exc, PineconeTimeoutError) or "timeout" in low:
        return ApiError(504, "Pinecone vector database request timed out. Please retry.")

    if isinstance(exc, PineconeConnectionError) or "connection" in low:
        return ApiError(503, "Unable to connect to Pinecone vector database. Please verify connectivity.")

    if isinstance(exc, NotFoundException):
        return ApiError(404, f"Pinecone index '{settings.PINECONE_INDEX_NAME}' was not found.")

    if isinstance(exc, (PineconeApiException, PineconeException)):
        return ApiError(503, f"Pinecone vector database error: {msg}")

    return ApiError(503, f"Pinecone service error: {msg}")


def get_pinecone_client() -> Optional[Pinecone]:
    """Return cached Pinecone client or None when PINECONE_API_KEY is unset."""
    global _pinecone_client, _pinecone_key
    if not is_pinecone_configured():
        logger.warning("[Pinecone] PINECONE_API_KEY is not configured.")
        return None

    api_key = settings.PINECONE_API_KEY.strip()
    if _pinecone_client is None or _pinecone_key != api_key:
        _pinecone_client = Pinecone(api_key=api_key)
        _pinecone_key = api_key
        _verified_indexes.clear()
    return _pinecone_client


async def close_pinecone_client() -> None:
    """Reset cached Pinecone client state on shutdown."""
    global _pinecone_client, _pinecone_key
    _pinecone_client = None
    _pinecone_key = None
    _verified_indexes.clear()


def _ensure_index_sync(index_name: str, dimension: int) -> str:
    """Ensure the configured Pinecone index exists with cosine metric and matching 768 dimensions."""
    client = get_pinecone_client()
    if client is None:
        raise ApiError(
            503,
            "Pinecone vector database is not configured. Please set PINECONE_API_KEY in backend environment.",
        )

    expected_dim = int(settings.GEMINI_EMBEDDING_DIM or 768)
    if int(dimension) != expected_dim:
        raise ApiError(
            500,
            f"Vector dimension mismatch: configured GEMINI_EMBEDDING_DIM is {expected_dim}, got {dimension}.",
        )

    if index_name in _verified_indexes:
        return _verified_indexes[index_name]

    try:
        if not client.has_index(index_name):
            logger.info(
                "[Pinecone] Creating serverless index '%s' (dimension=%d, metric=cosine, cloud=%s, region=%s)...",
                index_name,
                dimension,
                settings.PINECONE_CLOUD,
                settings.PINECONE_REGION,
            )
            client.create_index(
                name=index_name,
                dimension=dimension,
                metric="cosine",
                spec=ServerlessSpec(
                    cloud=settings.PINECONE_CLOUD,
                    region=settings.PINECONE_REGION,
                ),
            )
            # Wait briefly for index readiness
            for _ in range(30):
                desc = client.describe_index(index_name)
                if getattr(desc, "status", None) and getattr(desc.status, "ready", False):
                    break
                time.sleep(1.0)
        else:
            desc = client.describe_index(index_name)
            existing_dim = getattr(desc, "dimension", None)
            if existing_dim and int(existing_dim) != int(dimension):
                raise ApiError(
                    500,
                    (
                        f"Embedding dimension mismatch: Pinecone index '{index_name}' expects {existing_dim} dims, "
                        f"but Gemini Embeddings uses {dimension} dims. Do not insert {dimension}-d vectors into a {existing_dim}-d index; "
                        "create a new 768-dimensional index and update PINECONE_INDEX_NAME."
                    ),
                )

        desc = client.describe_index(index_name)
        host = getattr(desc, "host", "") or ""
        _verified_indexes[index_name] = host
        return host
    except ApiError:
        raise
    except Exception as exc:
        logger.error("[Pinecone] Index verification/creation error for '%s': %s", index_name, _sanitize_pinecone_error(str(exc)))
        raise map_pinecone_exception(exc) from exc


async def ensure_pinecone_index(
    index_name: Optional[str] = None,
    vector_size: Optional[int] = None,
) -> bool:
    """Async wrapper to verify or create the Pinecone index without recreating existing indexes."""
    target_index = (index_name or settings.PINECONE_INDEX_NAME or "studynest-ai").strip()
    target_dim = int(vector_size or settings.GEMINI_EMBEDDING_DIM or 768)
    await asyncio.to_thread(_ensure_index_sync, target_index, target_dim)
    return True


def _get_index_handle_sync(index_name: str, dimension: int):
    """Ensure index exists and return a Pinecone Index handle."""
    client = get_pinecone_client()
    if client is None:
        raise ApiError(
            503,
            "Pinecone vector database is not configured. Please set PINECONE_API_KEY in backend environment.",
        )
    host = _ensure_index_sync(index_name, dimension)
    return client.Index(name=index_name, host=host) if host else client.Index(index_name)


def _upsert_vectors_sync(
    chunks_with_vectors: list[dict[str, Any]],
    index_name: str,
) -> bool:
    """Upsert normalized 768-d chunk vectors and metadata into Pinecone in batches of 50."""
    if not chunks_with_vectors:
        return True

    expected_dim = int(settings.GEMINI_EMBEDDING_DIM or 768)
    vector_dim = len(chunks_with_vectors[0]["vector"])
    if vector_dim != expected_dim:
        raise ApiError(
            500,
            f"Cannot upsert vectors with dimension {vector_dim}; expected {expected_dim} for Gemini Embeddings.",
        )
    index = _get_index_handle_sync(index_name, vector_dim)

    # Group by userId namespace for tenant isolation
    by_namespace: dict[str, list[dict[str, Any]]] = {}
    for chunk in chunks_with_vectors:
        meta = chunk["metadata"]
        user_ns = str(meta["userId"])
        vector_record = {
            "id": str(chunk["id"]),
            "values": [float(v) for v in chunk["vector"]],
            "metadata": {
                "userId": user_ns,
                "documentId": str(meta["documentId"]),
                "filename": str(meta.get("filename") or meta.get("documentName") or "document.pdf"),
                "documentName": str(meta.get("documentName") or "Document"),
                "pageNumber": int(meta.get("pageNumber", 1)),
                "chunkIndex": int(meta.get("chunkIndex", 0)),
                "chunkId": str(chunk["id"]),
                "text": str(chunk.get("text", "")),
            },
        }
        by_namespace.setdefault(user_ns, []).append(vector_record)

    try:
        for namespace, records in by_namespace.items():
            for i in range(0, len(records), 50):
                batch = records[i : i + 50]
                index.upsert(vectors=batch, namespace=namespace)
        return True
    except ApiError:
        raise
    except Exception as exc:
        logger.error("[Pinecone] Upsert failed: %s", _sanitize_pinecone_error(str(exc)))
        raise map_pinecone_exception(exc) from exc


async def upsert_chunk_vectors(
    chunks_with_vectors: list[dict[str, Any]],
    index_name: Optional[str] = None,
) -> bool:
    """Asynchronously upsert chunk embeddings and metadata into Pinecone."""
    target_index = (index_name or settings.PINECONE_INDEX_NAME or "studynest-ai").strip()
    return await asyncio.to_thread(_upsert_vectors_sync, chunks_with_vectors, target_index)


def _query_vectors_sync(
    *,
    query_vector: list[float],
    user_id: str,
    document_ids: list[str],
    limit: int,
    index_name: str,
) -> list[dict[str, Any]]:
    """Query Pinecone with strict userId + optional documentId metadata filtering."""
    expected_dim = int(settings.GEMINI_EMBEDDING_DIM or 768)
    if len(query_vector) != expected_dim:
        raise ApiError(
            500,
            f"Query vector dimension mismatch: expected {expected_dim}, got {len(query_vector)}.",
        )
    index = _get_index_handle_sync(index_name, len(query_vector))
    user_str = str(user_id)

    metadata_filter: dict[str, Any] = {"userId": {"$eq": user_str}}
    clean_doc_ids = [str(did) for did in document_ids if str(did).strip()]
    if clean_doc_ids:
        metadata_filter["documentId"] = {"$in": clean_doc_ids}

    try:
        response = index.query(
            vector=[float(v) for v in query_vector],
            top_k=limit,
            namespace=user_str,
            filter=metadata_filter,
            include_metadata=True,
            include_values=False,
        )
    except ApiError:
        raise
    except Exception as exc:
        logger.error("[Pinecone] Query failed: %s", _sanitize_pinecone_error(str(exc)))
        raise map_pinecone_exception(exc) from exc

    matches = getattr(response, "matches", None)
    if matches is None and isinstance(response, dict):
        matches = response.get("matches", [])

    results: list[dict[str, Any]] = []
    for item in matches or []:
        meta = getattr(item, "metadata", None)
        if meta is None and isinstance(item, dict):
            meta = item.get("metadata") or {}
        meta = meta or {}
        score = getattr(item, "score", None)
        if score is None and isinstance(item, dict):
            score = item.get("score", 0.0)

        results.append(
            {
                "score": float(score or 0.0),
                "text": meta.get("text", ""),
                "pageNumber": int(meta.get("pageNumber", 1)),
                "documentId": meta.get("documentId"),
                "documentName": meta.get("documentName") or meta.get("filename") or "Unknown Document",
                "filename": meta.get("filename") or meta.get("documentName") or "document.pdf",
                "chunkIndex": meta.get("chunkIndex"),
            }
        )
    return results


async def search_similar_chunks(
    *,
    query_vector: list[float],
    user_id: str,
    document_ids: Optional[list[str]] = None,
    limit: int = 5,
    index_name: Optional[str] = None,
) -> list[dict[str, Any]]:
    """Perform user- and document-isolated cosine similarity search in Pinecone."""
    target_index = (index_name or settings.PINECONE_INDEX_NAME or "studynest-ai").strip()
    return await asyncio.to_thread(
        _query_vectors_sync,
        query_vector=query_vector,
        user_id=user_id,
        document_ids=document_ids or [],
        limit=limit,
        index_name=target_index,
    )


def _delete_document_vectors_sync(
    document_id: str,
    user_id: str,
    index_name: str,
    chunk_count: int = 0,
) -> bool:
    """Delete all Pinecone vectors belonging to a user's document."""
    client = get_pinecone_client()
    if client is None:
        return False

    try:
        host = _verified_indexes.get(index_name)
        if not host:
            if not client.has_index(index_name):
                return True
            desc = client.describe_index(index_name)
            host = getattr(desc, "host", "") or ""
            _verified_indexes[index_name] = host
        index = client.Index(name=index_name, host=host) if host else client.Index(index_name)

        user_ns = str(user_id)
        doc_prefix = f"{document_id}_"

        # Prefer prefix listing + ID deletion (supported on all Pinecone Serverless tiers)
        deleted_via_ids = False
        try:
            listed_ids: list[str] = []
            for id_batch in index.list(prefix=doc_prefix, namespace=user_ns):
                if isinstance(id_batch, (list, tuple)):
                    listed_ids.extend(str(vid) for vid in id_batch)
                elif id_batch:
                    listed_ids.append(str(id_batch))
            if listed_ids:
                for i in range(0, len(listed_ids), 100):
                    index.delete(ids=listed_ids[i : i + 100], namespace=user_ns)
                deleted_via_ids = True
        except Exception:
            deleted_via_ids = False

        if not deleted_via_ids:
            if chunk_count > 0:
                deterministic_ids = [f"{document_id}_{i}" for i in range(chunk_count)]
                for i in range(0, len(deterministic_ids), 100):
                    index.delete(ids=deterministic_ids[i : i + 100], namespace=user_ns)
            else:
                index.delete(
                    filter={"userId": {"$eq": user_ns}, "documentId": {"$eq": str(document_id)}},
                    namespace=user_ns,
                )
        return True
    except Exception as exc:
        logger.error(
            "[Pinecone] Failed to delete vectors for doc %s: %s",
            document_id,
            _sanitize_pinecone_error(str(exc)),
        )
        return False


async def delete_document_vectors(
    document_id: str,
    user_id: str,
    index_name: Optional[str] = None,
    chunk_count: int = 0,
) -> bool:
    """Asynchronously delete all Pinecone vectors associated with a user's document."""
    target_index = (index_name or settings.PINECONE_INDEX_NAME or "studynest-ai").strip()
    return await asyncio.to_thread(
        _delete_document_vectors_sync,
        document_id,
        user_id,
        target_index,
        chunk_count,
    )
