"""Centralized Gemini Embeddings service using official Google Gen AI SDK (`google-genai`)."""

import asyncio
import logging
import math
import re
from collections import OrderedDict
from typing import Any, Optional

from google import genai
from google.genai import errors as genai_errors
from google.genai import types as genai_types
from langchain_core.embeddings import Embeddings

from app.core.config import settings
from app.utils.exceptions import ApiError

logger = logging.getLogger("studynest.ai.embeddings")

_gemini_client: Optional[genai.Client] = None
_gemini_client_key: Optional[str] = None

# Bounded LRU cache for repeated identical query embeddings to avoid duplicate API calls
_QUERY_CACHE_MAX = 128
_query_cache: OrderedDict[tuple[str, int, str], list[float]] = OrderedDict()

# Gemini batchEmbedContents limit is up to 100 items per request; use smaller batches for RAM & TPM safety
DEFAULT_EMBED_BATCH_SIZE = 20
_MAX_RETRIES = 3


def is_embeddings_configured() -> bool:
    """Return True when a non-empty GEMINI_API_KEY and embedding model are configured."""
    return bool(
        settings.GEMINI_API_KEY
        and settings.GEMINI_API_KEY.strip()
        and settings.GEMINI_EMBEDDING_MODEL
        and settings.GEMINI_EMBEDDING_MODEL.strip()
    )


def _sanitize_gemini_error(raw: str) -> str:
    """Strip any potential Google API key from error text before logging or returning."""
    return re.sub(r"AIza[A-Za-z0-9_-]+", "[REDACTED_KEY]", raw or "")


def get_gemini_client() -> genai.Client:
    """Return cached official google.genai.Client initialized with GEMINI_API_KEY."""
    global _gemini_client, _gemini_client_key
    if not settings.GEMINI_API_KEY or not settings.GEMINI_API_KEY.strip():
        raise ApiError(
            503,
            "Gemini Embeddings service is unavailable. Please configure GEMINI_API_KEY in backend environment.",
        )

    api_key = settings.GEMINI_API_KEY.strip()
    if _gemini_client is None or _gemini_client_key != api_key:
        _gemini_client = genai.Client(api_key=api_key)
        _gemini_client_key = api_key
        _query_cache.clear()
    return _gemini_client


async def close_gemini_client() -> None:
    """Close cached Gemini Gen AI client resources cleanly on application shutdown."""
    global _gemini_client, _gemini_client_key
    if _gemini_client is not None:
        try:
            await _gemini_client.aio.aclose()
        except Exception:
            pass
        try:
            _gemini_client.close()
        except Exception:
            pass
        _gemini_client = None
        _gemini_client_key = None
    _query_cache.clear()


def _normalize_vector(values: list[float], expected_dim: int) -> list[float]:
    """Validate exact dimensionality and L2-normalize vector for cosine similarity."""
    floats = [float(v) for v in values]
    if len(floats) != expected_dim:
        raise ApiError(
            502,
            f"Gemini embedding dimension mismatch: expected {expected_dim}, got {len(floats)}.",
        )
    norm = math.sqrt(sum(v * v for v in floats))
    if norm > 0.0:
        return [v / norm for v in floats]
    return floats


def map_gemini_embedding_exception(exc: Exception) -> ApiError:
    """Map Google Gen AI SDK exceptions into clean, user-safe ApiError responses."""
    if isinstance(exc, ApiError):
        return exc

    msg = _sanitize_gemini_error(str(exc))
    low = msg.lower()
    code = getattr(exc, "code", None)

    if code in (401, 403) or "api_key_invalid" in low or "permission_denied" in low or "unauthorized" in low:
        return ApiError(503, "Gemini API authentication failed. Please verify GEMINI_API_KEY.")

    if code == 429 or "429" in low or "resource_exhausted" in low or "quota" in low or "rate limit" in low:
        return ApiError(429, "Gemini embedding rate limit reached. Please try again in a few moments.")

    if code == 404 or "not_found" in low:
        return ApiError(
            503,
            f"Configured Gemini embedding model '{settings.GEMINI_EMBEDDING_MODEL}' was not found.",
        )

    if code == 400 or "invalid_argument" in low:
        return ApiError(400, f"Gemini embedding request rejected: {msg}")

    if "timeout" in low or "timed out" in low:
        return ApiError(504, "Gemini embedding request timed out. Please try again.")

    if isinstance(exc, (genai_errors.ServerError, genai_errors.APIError)) or (code and code >= 500):
        return ApiError(503, f"Gemini embedding upstream service error: {msg}")

    return ApiError(502, f"Gemini embedding error: {msg or 'Failed to generate embeddings.'}")


def _is_retryable_error(exc: Exception) -> bool:
    """Check whether a Gemini API failure is transient (429 / 5xx / timeout)."""
    code = getattr(exc, "code", None)
    low = str(exc).lower()
    return (
        code in (429, 500, 502, 503, 504)
        or "429" in low
        or "resource_exhausted" in low
        or "rate limit" in low
        or "timeout" in low
        or "temporarily unavailable" in low
    )


def _extract_vectors(response: Any, expected_count: int, expected_dim: int) -> list[list[float]]:
    """Extract and validate embedding vectors from EmbedContentResponse."""
    embeddings = getattr(response, "embeddings", None) or []
    if len(embeddings) != expected_count:
        raise ApiError(
            502,
            f"Gemini returned {len(embeddings)} embeddings for {expected_count} inputs.",
        )
    return [_normalize_vector(list(item.values or []), expected_dim) for item in embeddings]


async def _embed_async_with_retry(
    contents: list[str] | str,
    *,
    model_name: str,
    task_type: str,
    output_dim: int,
) -> list[list[float]]:
    """Execute async Gemini embedding request with exponential backoff on rate limits."""
    client = get_gemini_client()
    config = genai_types.EmbedContentConfig(
        task_type=task_type,
        output_dimensionality=output_dim,
    )
    expected_count = 1 if isinstance(contents, str) else len(contents)

    last_exc: Optional[Exception] = None
    for attempt in range(_MAX_RETRIES):
        try:
            response = await client.aio.models.embed_content(
                model=model_name,
                contents=contents,
                config=config,
            )
            return _extract_vectors(response, expected_count, output_dim)
        except Exception as exc:
            last_exc = exc
            if attempt < _MAX_RETRIES - 1 and _is_retryable_error(exc):
                delay = 1.0 * (2**attempt)
                logger.warning(
                    "[Gemini Embeddings] Transient error (attempt %d/%d), retrying in %.1fs: %s",
                    attempt + 1,
                    _MAX_RETRIES,
                    delay,
                    _sanitize_gemini_error(str(exc)),
                )
                await asyncio.sleep(delay)
                continue
            logger.error("[Gemini Embeddings] API failure: %s", _sanitize_gemini_error(str(exc)))
            raise map_gemini_embedding_exception(exc) from exc

    raise map_gemini_embedding_exception(last_exc or RuntimeError("Unknown Gemini embedding failure"))


def _embed_sync_with_retry(
    contents: list[str] | str,
    *,
    model_name: str,
    task_type: str,
    output_dim: int,
) -> list[list[float]]:
    """Execute synchronous Gemini embedding request with exponential backoff."""
    import time

    client = get_gemini_client()
    config = genai_types.EmbedContentConfig(
        task_type=task_type,
        output_dimensionality=output_dim,
    )
    expected_count = 1 if isinstance(contents, str) else len(contents)

    last_exc: Optional[Exception] = None
    for attempt in range(_MAX_RETRIES):
        try:
            response = client.models.embed_content(
                model=model_name,
                contents=contents,
                config=config,
            )
            return _extract_vectors(response, expected_count, output_dim)
        except Exception as exc:
            last_exc = exc
            if attempt < _MAX_RETRIES - 1 and _is_retryable_error(exc):
                time.sleep(1.0 * (2**attempt))
                continue
            logger.error("[Gemini Embeddings] Sync API failure: %s", _sanitize_gemini_error(str(exc)))
            raise map_gemini_embedding_exception(exc) from exc

    raise map_gemini_embedding_exception(last_exc or RuntimeError("Unknown Gemini embedding failure"))


class GeminiLangChainEmbeddings(Embeddings):
    """LangChain-compatible Gemini Embeddings adapter (`gemini-embedding-001`, 768 dims)."""

    def __init__(
        self,
        model_name: Optional[str] = None,
        output_dimensionality: Optional[int] = None,
        batch_size: int = DEFAULT_EMBED_BATCH_SIZE,
    ) -> None:
        self.model_name = (model_name or settings.GEMINI_EMBEDDING_MODEL or "gemini-embedding-001").strip()
        self.output_dimensionality = int(output_dimensionality or settings.GEMINI_EMBEDDING_DIM or 768)
        self.batch_size = max(1, min(batch_size, 100))

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Embed document texts synchronously using RETRIEVAL_DOCUMENT task type."""
        if not texts:
            return []
        cleaned = [t.strip() for t in texts]
        if any(not t for t in cleaned):
            raise ApiError(400, "Cannot generate embeddings for empty text chunks.")

        # Deduplicate identical chunks within call to reduce unnecessary API requests
        unique_texts = list(dict.fromkeys(cleaned))
        unique_map: dict[str, list[float]] = {}
        for start in range(0, len(unique_texts), self.batch_size):
            batch = unique_texts[start : start + self.batch_size]
            vectors = _embed_sync_with_retry(
                batch,
                model_name=self.model_name,
                task_type="RETRIEVAL_DOCUMENT",
                output_dim=self.output_dimensionality,
            )
            for txt, vec in zip(batch, vectors):
                unique_map[txt] = vec
        return [unique_map[t] for t in cleaned]

    def embed_query(self, text: str) -> list[float]:
        """Embed a single query synchronously using RETRIEVAL_QUERY task type."""
        cleaned = (text or "").strip()
        if not cleaned:
            raise ApiError(400, "Query text cannot be empty when generating embeddings.")

        cache_key = (self.model_name, self.output_dimensionality, cleaned)
        if cache_key in _query_cache:
            _query_cache.move_to_end(cache_key)
            return list(_query_cache[cache_key])

        vec = _embed_sync_with_retry(
            cleaned,
            model_name=self.model_name,
            task_type="RETRIEVAL_QUERY",
            output_dim=self.output_dimensionality,
        )[0]
        _query_cache[cache_key] = vec
        if len(_query_cache) > _QUERY_CACHE_MAX:
            _query_cache.popitem(last=False)
        return list(vec)

    async def aembed_documents(self, texts: list[str]) -> list[list[float]]:
        """Embed document texts asynchronously using RETRIEVAL_DOCUMENT task type."""
        if not texts:
            return []
        cleaned = [t.strip() for t in texts]
        if any(not t for t in cleaned):
            raise ApiError(400, "Cannot generate embeddings for empty text chunks.")

        unique_texts = list(dict.fromkeys(cleaned))
        unique_map: dict[str, list[float]] = {}
        for start in range(0, len(unique_texts), self.batch_size):
            batch = unique_texts[start : start + self.batch_size]
            vectors = await _embed_async_with_retry(
                batch,
                model_name=self.model_name,
                task_type="RETRIEVAL_DOCUMENT",
                output_dim=self.output_dimensionality,
            )
            for txt, vec in zip(batch, vectors):
                unique_map[txt] = vec
        return [unique_map[t] for t in cleaned]

    async def aembed_query(self, text: str) -> list[float]:
        """Embed a single query asynchronously using RETRIEVAL_QUERY task type."""
        cleaned = (text or "").strip()
        if not cleaned:
            raise ApiError(400, "Query text cannot be empty when generating embeddings.")

        cache_key = (self.model_name, self.output_dimensionality, cleaned)
        if cache_key in _query_cache:
            _query_cache.move_to_end(cache_key)
            return list(_query_cache[cache_key])

        vec = (
            await _embed_async_with_retry(
                cleaned,
                model_name=self.model_name,
                task_type="RETRIEVAL_QUERY",
                output_dim=self.output_dimensionality,
            )
        )[0]
        _query_cache[cache_key] = vec
        if len(_query_cache) > _QUERY_CACHE_MAX:
            _query_cache.popitem(last=False)
        return list(vec)


def get_langchain_embeddings(
    model_name: Optional[str] = None,
    output_dimensionality: Optional[int] = None,
    batch_size: int = DEFAULT_EMBED_BATCH_SIZE,
) -> GeminiLangChainEmbeddings:
    """Return a LangChain Embeddings instance backed by Gemini Embeddings API."""
    return GeminiLangChainEmbeddings(
        model_name=model_name,
        output_dimensionality=output_dimensionality,
        batch_size=batch_size,
    )


async def embed_documents_batched(
    texts: list[str],
    *,
    batch_size: int = DEFAULT_EMBED_BATCH_SIZE,
) -> list[list[float]]:
    """Generate 768-d RETRIEVAL_DOCUMENT embeddings via Gemini Embeddings API in controlled batches."""
    if not texts:
        return []
    client = get_langchain_embeddings(batch_size=batch_size)
    try:
        return await client.aembed_documents(texts)
    except ApiError:
        raise
    except Exception as exc:
        logger.error("[Gemini Embeddings] Document embedding failed: %s", _sanitize_gemini_error(str(exc)))
        raise map_gemini_embedding_exception(exc) from exc


async def embed_query(query: str) -> list[float]:
    """Generate a 768-d RETRIEVAL_QUERY embedding using the same Gemini embedding model."""
    client = get_langchain_embeddings()
    try:
        return await client.aembed_query(query)
    except ApiError:
        raise
    except Exception as exc:
        logger.error("[Gemini Embeddings] Query embedding failed: %s", _sanitize_gemini_error(str(exc)))
        raise map_gemini_embedding_exception(exc) from exc
