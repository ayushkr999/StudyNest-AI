"""Application settings loaded from environment variables."""

import os
from functools import lru_cache
from pathlib import Path
from dotenv import dotenv_values, load_dotenv
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]
ENV_FILE = BACKEND_ROOT / ".env"
RENDER_SECRET_ENV_FILE = Path("/etc/secrets/.env")

_ENV_FILES_ORDER = (ENV_FILE, RENDER_SECRET_ENV_FILE, Path(".env"))


def _clean_str(val: object) -> str:
    if val is None:
        return ""
    cleaned = str(val).strip()
    if len(cleaned) >= 2 and cleaned[0] in "\"'" and cleaned[-1] == cleaned[0]:
        cleaned = cleaned[1:-1].strip()
    return cleaned


def load_backend_env() -> None:
    """Load `backend/.env` or Render `/etc/secrets/.env` without overriding non-empty OS env vars."""
    # 1. Normalize any OS env keys with accidental whitespace or wrong case (e.g. 'PINECONE_API_KEY ')
    for existing_key in list(os.environ.keys()):
        canonical_key = existing_key.strip().upper()
        if canonical_key and canonical_key != existing_key:
            val = _clean_str(os.environ.get(existing_key))
            if val and not _clean_str(os.environ.get(canonical_key)):
                os.environ[canonical_key] = val

    # 2. Fill missing or blank os.environ entries from .env / Render Secret Files
    seen_paths: set[Path] = set()
    for candidate in _ENV_FILES_ORDER:
        try:
            resolved = candidate.resolve()
        except OSError:
            resolved = candidate
        if resolved in seen_paths or not candidate.is_file():
            continue
        seen_paths.add(resolved)
        file_values = dotenv_values(candidate)
        for key, val in file_values.items():
            if not key or val is None:
                continue
            canonical_key = key.strip()
            cleaned = _clean_str(val)
            if not cleaned:
                continue
            current = _clean_str(os.environ.get(canonical_key))
            if not current:
                os.environ[canonical_key] = cleaned
        load_dotenv(dotenv_path=candidate, override=False)


load_backend_env()


def clean_env_value(value: object) -> object:
    """Trim whitespace and accidental wrapping quotes on environment values."""
    if not isinstance(value, str):
        return value
    cleaned = value.strip()
    if len(cleaned) >= 2 and cleaned[0] in "\"'" and cleaned[-1] == cleaned[0]:
        cleaned = cleaned[1:-1].strip()
    return cleaned


class Settings(BaseSettings):
    """Centralized configuration for StudyNest AI FastAPI backend."""

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE) if ENV_FILE.exists() else ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Server
    PORT: int = 8000
    ENVIRONMENT: str = ""
    NODE_ENV: str = "development"
    CLIENT_URL: str = "http://localhost:5173"

    # MongoDB Atlas
    MONGO_URI: str = "mongodb://127.0.0.1:27017/studynest"
    MONGO_DB_NAME: str = ""

    # Authentication
    JWT_SECRET: str = "studynest_jwt_secret_dev_key_replace_in_prod_1234567890"
    JWT_EXPIRES_IN: str = "7d"

    # Groq API (OpenAI-compatible LLM)
    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "openai/gpt-oss-120b"
    GROQ_BASE_URL: str = "https://api.groq.com/openai/v1"
    GROQ_TEMPERATURE: float = 0.4
    GROQ_MAX_TOKENS: int = 2048
    GROQ_TIMEOUT: float = 60.0

    # Gemini Embeddings API (google-genai SDK, gemini-embedding-001, 768 dimensions)
    GEMINI_API_KEY: str = ""
    GEMINI_EMBEDDING_MODEL: str = "gemini-embedding-001"
    GEMINI_EMBEDDING_DIM: int = 768

    # Pinecone Vector Database
    PINECONE_API_KEY: str = ""
    PINECONE_INDEX_NAME: str = "studynest-ai"
    PINECONE_CLOUD: str = "aws"
    PINECONE_REGION: str = "us-east-1"

    # Storage
    STORAGE_PROVIDER: str = "local"
    STORAGE_DIR: str = "uploads"

    @field_validator(
        "ENVIRONMENT",
        "NODE_ENV",
        "CLIENT_URL",
        "MONGO_URI",
        "MONGO_DB_NAME",
        "JWT_SECRET",
        "JWT_EXPIRES_IN",
        "GROQ_API_KEY",
        "GROQ_MODEL",
        "GROQ_BASE_URL",
        "GEMINI_API_KEY",
        "GEMINI_EMBEDDING_MODEL",
        "PINECONE_API_KEY",
        "PINECONE_INDEX_NAME",
        "PINECONE_CLOUD",
        "PINECONE_REGION",
        "STORAGE_PROVIDER",
        "STORAGE_DIR",
        mode="before",
    )
    @classmethod
    def _strip_quotes_and_whitespace(cls, v: object) -> object:
        return clean_env_value(v)

    @property
    def runtime_env(self) -> str:
        """Return effective environment name (production/development)."""
        return (self.ENVIRONMENT or self.NODE_ENV or "development").strip().lower()

    @property
    def is_production(self) -> bool:
        """Check whether backend is running in production or Render HTTPS mode."""
        return self.runtime_env == "production" or bool(
            os.environ.get("RENDER") or os.environ.get("RENDER_EXTERNAL_URL")
        )

    @property
    def allowed_origins(self) -> list[str]:
        """Return deduplicated list of allowed CORS origins."""
        env_origins = [
            part.strip()
            for part in (self.CLIENT_URL or "").split(",")
            if part and part.strip()
        ]
        candidates = [
            "https://study-nest-ai-eight.vercel.app",
            *env_origins,
            "https://studynest-3zx8s6boc-devayush761-7213s-projects.vercel.app",
            "http://localhost:5173",
            "http://127.0.0.1:5173",
        ]
        seen: set[str] = set()
        origins: list[str] = []
        for origin in candidates:
            cleaned = (origin or "").strip().rstrip("/")
            if cleaned and cleaned not in seen:
                seen.add(cleaned)
                origins.append(cleaned)
        return origins

    @property
    def uploads_path(self) -> Path:
        """Resolve local uploads directory relative to backend root."""
        storage = Path(self.STORAGE_DIR)
        if storage.is_absolute():
            return storage
        return BACKEND_ROOT / storage

    @property
    def jwt_expire_seconds(self) -> int:
        """Convert JWT_EXPIRES_IN string (e.g. '7d', '24h', '3600') to seconds."""
        raw = (self.JWT_EXPIRES_IN or "7d").strip().lower()
        if raw.isdigit():
            return int(raw)
        unit = raw[-1]
        try:
            value = int(raw[:-1])
        except ValueError:
            return 7 * 24 * 60 * 60
        multipliers = {"s": 1, "m": 60, "h": 3600, "d": 86400}
        return value * multipliers.get(unit, 86400)


@lru_cache
def get_settings() -> Settings:
    """Return cached Settings instance after ensuring backend/.env is loaded."""
    load_backend_env()
    return Settings()


def reload_settings() -> Settings:
    """Clear settings cache and reload environment variables."""
    global settings
    get_settings.cache_clear()
    settings = get_settings()
    return settings


settings = get_settings()
