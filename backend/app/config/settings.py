"""Application settings loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]
ENV_FILE = BACKEND_ROOT / ".env"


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

    @property
    def runtime_env(self) -> str:
        """Return effective environment name (production/development)."""
        return (self.ENVIRONMENT or self.NODE_ENV or "development").strip().lower()

    @property
    def is_production(self) -> bool:
        """Check whether backend is running in production mode."""
        return self.runtime_env == "production"

    @property
    def allowed_origins(self) -> list[str]:
        """Return deduplicated list of allowed CORS origins."""
        candidates = [
            self.CLIENT_URL,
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
    """Return cached Settings instance."""
    return Settings()


settings = get_settings()
