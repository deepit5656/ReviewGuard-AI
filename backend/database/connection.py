"""
MongoDB connection management using Motor (async driver).
Provides a single database client shared across the application lifetime
via FastAPI's lifespan dependency injection.
"""
from __future__ import annotations

import logging
from typing import AsyncGenerator

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from backend.utils.config import get_settings

logger = logging.getLogger(__name__)

# Module-level client — initialised once at startup, closed at shutdown
_client: AsyncIOMotorClient | None = None


async def connect_db() -> None:
    """Open the MongoDB connection. Called from FastAPI lifespan startup."""
    global _client
    settings = get_settings()
    logger.info("Connecting to MongoDB at %s", settings.mongodb_url)
    _client = AsyncIOMotorClient(
        settings.mongodb_url,
        serverSelectionTimeoutMS=5000,
        connectTimeoutMS=5000,
    )
    # Verify connectivity eagerly so startup fails fast on misconfiguration
    await _client.admin.command("ping")
    logger.info("MongoDB connection established — database: %s", settings.mongodb_db_name)


async def close_db() -> None:
    """Close the MongoDB connection. Called from FastAPI lifespan shutdown."""
    global _client
    if _client is not None:
        _client.close()
        _client = None
        logger.info("MongoDB connection closed")


def get_database() -> AsyncIOMotorDatabase:
    """Return the active database handle (used as a FastAPI dependency)."""
    if _client is None:
        raise RuntimeError("Database not connected — call connect_db() first")
    settings = get_settings()
    return _client[settings.mongodb_db_name]


async def get_db() -> AsyncGenerator[AsyncIOMotorDatabase, None]:
    """FastAPI dependency that yields the database handle."""
    yield get_database()
