"""Centralized Groq LLM client using AsyncOpenAI against Groq's OpenAI-compatible API."""

import json
import logging
import re
from typing import Any, Optional, TypeVar
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate
from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AsyncOpenAI,
    AuthenticationError,
    BadRequestError,
    NotFoundError,
    RateLimitError,
)
from pydantic import BaseModel, ValidationError

from app.core.config import settings
from app.utils.exceptions import ApiError

logger = logging.getLogger("studynest.ai.llm")

T = TypeVar("T", bound=BaseModel)

_groq_client: Optional[AsyncOpenAI] = None
_groq_client_key: Optional[str] = None
_groq_client_base_url: Optional[str] = None


def is_groq_configured() -> bool:
    """Return True if a non-empty GROQ_API_KEY is configured."""
    return bool(settings.GROQ_API_KEY and settings.GROQ_API_KEY.strip())


def get_groq_client() -> AsyncOpenAI:
    """Return centralized AsyncOpenAI client configured for Groq's OpenAI-compatible API."""
    global _groq_client, _groq_client_key, _groq_client_base_url
    if not is_groq_configured():
        raise ApiError(
            503,
            "Groq AI service is currently unavailable. Please configure GROQ_API_KEY in backend environment.",
        )

    api_key = settings.GROQ_API_KEY.strip()
    base_url = (settings.GROQ_BASE_URL or "https://api.groq.com/openai/v1").strip()

    if (
        _groq_client is None
        or _groq_client_key != api_key
        or _groq_client_base_url != base_url
    ):
        _groq_client = AsyncOpenAI(
            api_key=api_key,
            base_url=base_url,
            timeout=settings.GROQ_TIMEOUT,
            max_retries=2,
        )
        _groq_client_key = api_key
        _groq_client_base_url = base_url

    return _groq_client


# Initialize module-level client when GROQ_API_KEY is available
groq_client: Optional[AsyncOpenAI] = (
    AsyncOpenAI(
        api_key=settings.GROQ_API_KEY.strip(),
        base_url=(settings.GROQ_BASE_URL or "https://api.groq.com/openai/v1").strip(),
        timeout=settings.GROQ_TIMEOUT,
        max_retries=2,
    )
    if is_groq_configured()
    else None
)


async def close_groq_client() -> None:
    """Close centralized AsyncOpenAI client cleanly on shutdown."""
    global _groq_client, _groq_client_key, _groq_client_base_url, groq_client
    if _groq_client is not None:
        await _groq_client.close()
        _groq_client = None
        _groq_client_key = None
        _groq_client_base_url = None
    if groq_client is not None:
        await groq_client.close()
        groq_client = None


def _sanitize_error_text(raw: str) -> str:
    """Strip any potential API keys or bearer secrets from error strings."""
    sanitized = re.sub(r"gsk_[A-Za-z0-9_-]+", "[REDACTED_KEY]", raw or "")
    sanitized = re.sub(r"sk-[A-Za-z0-9_-]+", "[REDACTED_KEY]", sanitized)
    return sanitized


def map_groq_exception(exc: Exception) -> ApiError:
    """Map OpenAI/Groq SDK and validation errors into clean, user-safe ApiError responses."""
    if isinstance(exc, ApiError):
        return exc

    raw_msg = _sanitize_error_text(str(exc))
    low = raw_msg.lower()

    if isinstance(exc, AuthenticationError):
        return ApiError(503, "Groq AI authentication failed. Please verify GROQ_API_KEY.")

    if isinstance(exc, RateLimitError):
        return ApiError(429, "AI rate limit reached. Please try again in a few moments.")

    if isinstance(exc, APITimeoutError):
        return ApiError(504, "Groq AI request timed out. Please try again.")

    if isinstance(exc, APIConnectionError):
        return ApiError(503, "Unable to reach Groq AI service. Check network connectivity and retry.")

    if isinstance(exc, NotFoundError) or "model_not_found" in low or "decommissioned" in low:
        return ApiError(
            503,
            f"Configured Groq model '{settings.GROQ_MODEL}' is unavailable. Please update GROQ_MODEL.",
        )

    if isinstance(exc, BadRequestError):
        if any(tok in low for tok in ("context_length", "token", "too long", "reduce the length", "413")):
            return ApiError(
                400,
                "Input exceeds Groq model token limit. Please shorten your prompt or study material.",
            )
        return ApiError(400, f"AI request was rejected: {raw_msg}")

    if isinstance(exc, APIStatusError):
        status = getattr(exc, "status_code", 502)
        if status == 429:
            return ApiError(429, "AI rate limit reached. Please try again in a few moments.")
        if status == 413:
            return ApiError(
                400,
                "Input exceeds Groq model token limit. Please shorten your prompt or study material.",
            )
        if status in (401, 403):
            return ApiError(503, "Groq AI authentication failed. Please verify GROQ_API_KEY.")
        return ApiError(502, "Groq AI upstream service error. Please try again.")

    if isinstance(exc, (json.JSONDecodeError, ValidationError)):
        return ApiError(502, "AI returned an invalid structured response. Please retry.")

    if "429" in low or "rate_limit" in low or "quota" in low:
        return ApiError(429, "AI rate limit reached. Please try again in a few moments.")

    if "timeout" in low:
        return ApiError(504, "Groq AI request timed out. Please try again.")

    return ApiError(500, f"Groq AI Error: {raw_msg or 'Failed to generate response.'}")


def _to_openai_messages(
    prompt_template: ChatPromptTemplate,
    variables: dict[str, Any],
) -> list[dict[str, str]]:
    """Render a LangChain ChatPromptTemplate into OpenAI chat message dicts."""
    lc_messages: list[BaseMessage] = prompt_template.format_messages(**variables)
    formatted: list[dict[str, str]] = []
    for msg in lc_messages:
        if isinstance(msg, SystemMessage):
            role = "system"
        elif isinstance(msg, AIMessage):
            role = "assistant"
        elif isinstance(msg, HumanMessage):
            role = "user"
        else:
            role = "user"
        content = msg.content if isinstance(msg.content, str) else json.dumps(msg.content)
        formatted.append({"role": role, "content": content})
    return formatted


async def invoke_text_chain(
    prompt_template: ChatPromptTemplate,
    variables: dict[str, Any],
    *,
    temperature: Optional[float] = None,
    max_tokens: Optional[int] = None,
) -> str:
    """Execute an asynchronous Groq chat completion using a LangChain ChatPromptTemplate."""
    client = get_groq_client()
    messages = _to_openai_messages(prompt_template, variables)
    effective_temp = settings.GROQ_TEMPERATURE if temperature is None else temperature
    effective_max_tokens = settings.GROQ_MAX_TOKENS if max_tokens is None else max_tokens

    try:
        completion = await client.chat.completions.create(
            model=settings.GROQ_MODEL,
            messages=messages,
            temperature=effective_temp,
            max_tokens=effective_max_tokens,
        )
        choices = getattr(completion, "choices", None) or []
        content = (choices[0].message.content or "").strip() if choices else ""
        if not content:
            raise ApiError(502, "Groq AI returned an empty response. Please try again.")
        return content
    except Exception as exc:
        logger.error("[Groq LLM Error]: %s", _sanitize_error_text(str(exc)))
        raise map_groq_exception(exc) from exc


def _extract_json_block(raw_text: str) -> str:
    """Strip optional markdown code fences around JSON responses."""
    cleaned = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", cleaned, re.IGNORECASE)
    if fence_match:
        return fence_match.group(1).strip()
    return cleaned


async def invoke_structured_chain(
    prompt_template: ChatPromptTemplate,
    variables: dict[str, Any],
    output_schema: type[T],
    *,
    temperature: float = 0.2,
    max_tokens: Optional[int] = None,
) -> T:
    """Execute an asynchronous Groq completion enforcing JSON schema validation."""
    client = get_groq_client()
    messages = _to_openai_messages(prompt_template, variables)
    effective_max_tokens = settings.GROQ_MAX_TOKENS if max_tokens is None else max_tokens

    schema_json = json.dumps(output_schema.model_json_schema())
    schema_instruction = (
        "\n\nRespond ONLY with valid JSON matching this exact JSON Schema:\n"
        f"{schema_json}"
    )
    if messages and messages[0]["role"] == "system":
        messages[0]["content"] = messages[0]["content"] + schema_instruction
    else:
        messages.insert(0, {"role": "system", "content": f"Output valid JSON.{schema_instruction}"})

    try:
        try:
            completion = await client.chat.completions.create(
                model=settings.GROQ_MODEL,
                messages=messages,
                temperature=temperature,
                max_tokens=effective_max_tokens,
                response_format={"type": "json_object"},
            )
        except BadRequestError as mode_exc:
            # Fallback if a specific Groq model rejects response_format=json_object
            low_mode = str(mode_exc).lower()
            if "response_format" in low_mode or "validate json" in low_mode or "json_validate_failed" in low_mode:
                completion = await client.chat.completions.create(
                    model=settings.GROQ_MODEL,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=effective_max_tokens,
                )
            else:
                raise

        choices = getattr(completion, "choices", None) or []
        raw_content = (choices[0].message.content or "").strip() if choices else ""
        if not raw_content:
            raise ApiError(502, "Groq AI returned an empty response. Please try again.")

        json_str = _extract_json_block(raw_content)
        parsed = json.loads(json_str)
        return output_schema.model_validate(parsed)
    except Exception as exc:
        logger.error("[Groq Structured Output Error]: %s", _sanitize_error_text(str(exc)))
        raise map_groq_exception(exc) from exc
