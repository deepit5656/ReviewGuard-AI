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

from mongomock_motor import AsyncMongoMockClient

# Module-level client — initialised once at startup, closed at shutdown
_client: AsyncMongoMockClient | None = None


async def connect_db() -> None:
    """Open the MongoDB connection. Called from FastAPI lifespan startup."""
    global _client
    settings = get_settings()
    logger.info("Using in-memory mock MongoDB (mongomock) for demo purposes")
    _client = AsyncMongoMockClient()
    logger.info("MongoDB mock connection established — database: %s", settings.mongodb_db_name)


async def close_db() -> None:
    """Close the MongoDB connection. Called from FastAPI lifespan shutdown."""
    global _client
    if _client is not None:
        _client = None
        logger.info("MongoDB mock connection closed")


def get_database() -> AsyncIOMotorDatabase:
    """Return the active database handle (used as a FastAPI dependency)."""
    if _client is None:
        raise RuntimeError("Database not connected — call connect_db() first")
    settings = get_settings()
    return _client[settings.mongodb_db_name]


async def get_db() -> AsyncGenerator[AsyncIOMotorDatabase, None]:
    """FastAPI dependency that yields the database handle."""
    yield get_database()
