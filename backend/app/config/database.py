"""Asynchronous MongoDB connection manager using PyMongo Async API."""

import logging
from typing import Optional
from urllib.parse import urlparse
from pymongo import AsyncMongoClient
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import ConfigurationError

from app.config.settings import settings
from app.utils.exceptions import ApiError

logger = logging.getLogger("studynest.database")

_client: Optional[AsyncMongoClient] = None
_database: Optional[AsyncDatabase] = None
_is_connected: bool = False


def _resolve_db_name(uri: str) -> str:
    """Extract database name from MONGO_URI or fallback to configured default."""
    if settings.MONGO_DB_NAME:
        return settings.MONGO_DB_NAME
    parsed = urlparse(uri)
    path_name = (parsed.path or "").lstrip("/")
    if path_name:
        return path_name.split("/")[0]
    return "studynest"


async def connect_db() -> None:
    """Initialize AsyncMongoClient and verify MongoDB connectivity."""
    global _client, _database, _is_connected

    if _is_connected and _client is not None:
        return

    try:
        _client = AsyncMongoClient(
            settings.MONGO_URI,
            serverSelectionTimeoutMS=10000,
        )
        try:
            _database = _client.get_default_database()
        except ConfigurationError:
            _database = _client[_resolve_db_name(settings.MONGO_URI)]

        await _client.admin.command("ping")
        _is_connected = True
        logger.info("[MongoDB] Connected successfully to database '%s'", _database.name)
    except Exception as exc:
        _is_connected = False
        logger.error("[MongoDB] Connection error: %s", exc)
        if settings.is_production:
            raise


async def close_db() -> None:
    """Close AsyncMongoClient cleanly on application shutdown."""
    global _client, _database, _is_connected
    if _client is not None:
        await _client.close()
        _client = None
        _database = None
        _is_connected = False
        logger.info("[MongoDB] Connection closed.")


def is_db_connected() -> bool:
    """Return current MongoDB connection state."""
    return _is_connected and _database is not None


def get_database() -> AsyncDatabase:
    """Return active AsyncDatabase instance or raise 503 if unavailable."""
    if _database is None or not _is_connected:
        raise ApiError(503, "Database connection is not available.")
    return _database
