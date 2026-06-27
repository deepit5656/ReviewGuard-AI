"""
User repository — all MongoDB operations for the users collection.
Keeps database logic out of services and API routes.
"""
from __future__ import annotations

import logging
from datetime import datetime
from typing import Optional

from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase

from backend.utils.helpers import utcnow

logger = logging.getLogger(__name__)

COLLECTION = "users"


class UserRepository:
    def __init__(self, db: AsyncIOMotorDatabase) -> None:
        self._col = db[COLLECTION]

    async def create_indexes(self) -> None:
        """Ensure unique index on email field."""
        await self._col.create_index("email", unique=True)

    async def find_by_email(self, email: str) -> Optional[dict]:
        return await self._col.find_one({"email": email.lower()})

    async def find_by_id(self, user_id: str) -> Optional[dict]:
        try:
            return await self._col.find_one({"_id": ObjectId(user_id)})
        except Exception:
            return None

    async def create(self, email: str, hashed_password: str, full_name: str) -> dict:
        doc = {
            "email": email.lower(),
            "hashed_password": hashed_password,
            "full_name": full_name,
            "created_at": utcnow(),
            "is_active": True,
        }
        result = await self._col.insert_one(doc)
        doc["_id"] = result.inserted_id
        logger.info("Created user %s", email)
        return doc

    async def update_last_login(self, user_id: str) -> None:
        await self._col.update_one(
            {"_id": ObjectId(user_id)},
            {"$set": {"last_login": utcnow()}},
        )
