"""
Analysis repository — stores and retrieves review prediction results.
Supports paginated history queries and aggregate analytics.
"""
from __future__ import annotations

import logging
from typing import Optional

from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase

from backend.utils.helpers import utcnow

logger = logging.getLogger(__name__)

COLLECTION = "analyses"


class AnalysisRepository:
    def __init__(self, db: AsyncIOMotorDatabase) -> None:
        self._col = db[COLLECTION]

    async def create_indexes(self) -> None:
        await self._col.create_index("user_id")
        await self._col.create_index("created_at")
        await self._col.create_index("prediction")

    async def save_single(self, user_id: Optional[str], result: dict) -> dict:
        """Persist a single-review analysis result."""
        doc = {
            "user_id": user_id,
            "type": "single",
            "review_text": result.get("review_text", ""),
            "prediction": result.get("prediction"),
            "confidence": result.get("confidence"),
            "trust_score": result.get("trust_score"),
            "sentiment": result.get("sentiment"),
            "explanation": result.get("explanation"),
            "suspicious_flags": result.get("suspicious_flags", []),
            "created_at": utcnow(),
        }
        res = await self._col.insert_one(doc)
        doc["_id"] = str(res.inserted_id)
        return doc

    async def save_batch(self, user_id: Optional[str], batch_result: dict) -> dict:
        """Persist a batch CSV analysis summary."""
        doc = {
            "user_id": user_id,
            "type": "batch",
            "filename": batch_result.get("filename"),
            "total_reviews": batch_result.get("total_reviews"),
            "fake_count": batch_result.get("fake_count"),
            "genuine_count": batch_result.get("genuine_count"),
            "avg_trust_score": batch_result.get("avg_trust_score"),
            "sentiment_distribution": batch_result.get("sentiment_distribution"),
            "rating_distribution": batch_result.get("rating_distribution"),
            "suspicious_reviews": batch_result.get("suspicious_reviews", []),
            "created_at": utcnow(),
        }
        res = await self._col.insert_one(doc)
        doc["_id"] = str(res.inserted_id)
        return doc

    async def get_history(
        self,
        user_id: Optional[str],
        page: int = 1,
        page_size: int = 20,
        analysis_type: Optional[str] = None,
    ) -> dict:
        """Return paginated history for a user."""
        query: dict = {}
        if user_id:
            query["user_id"] = user_id
        if analysis_type:
            query["type"] = analysis_type

        total = await self._col.count_documents(query)
        skip = (page - 1) * page_size
        cursor = (
            self._col.find(query)
            .sort("created_at", -1)
            .skip(skip)
            .limit(page_size)
        )
        items = []
        async for doc in cursor:
            doc["_id"] = str(doc["_id"])
            items.append(doc)

        return {
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size,
            "pages": max(1, -(-total // page_size)),  # ceiling division
        }

    async def get_by_id(self, analysis_id: str) -> Optional[dict]:
        try:
            doc = await self._col.find_one({"_id": ObjectId(analysis_id)})
            if doc:
                doc["_id"] = str(doc["_id"])
            return doc
        except Exception:
            return None

    async def delete_by_id(self, analysis_id: str) -> bool:
        try:
            result = await self._col.delete_one({"_id": ObjectId(analysis_id)})
            return result.deleted_count > 0
        except Exception:
            return False

    async def get_dashboard_stats(self, user_id: Optional[str] = None) -> dict:
        """Aggregate statistics for the analytics dashboard."""
        match_stage: dict = {}
        if user_id:
            match_stage["user_id"] = user_id

        pipeline = [
            {"$match": match_stage},
            {
                "$group": {
                    "_id": None,
                    "total_analyses": {"$sum": 1},
                    "total_fake": {
                        "$sum": {
                            "$cond": [{"$eq": ["$prediction", "FAKE"]}, 1, 0]
                        }
                    },
                    "total_genuine": {
                        "$sum": {
                            "$cond": [{"$eq": ["$prediction", "GENUINE"]}, 1, 0]
                        }
                    },
                    "avg_trust_score": {"$avg": "$trust_score"},
                    "avg_confidence": {"$avg": "$confidence"},
                }
            },
        ]

        docs = await self._col.aggregate(pipeline).to_list(length=1)
        if not docs:
            return {
                "total_analyses": 0,
                "total_fake": 0,
                "total_genuine": 0,
                "avg_trust_score": 0,
                "avg_confidence": 0,
            }
        result = docs[0]
        result.pop("_id", None)
        # Round floats
        result["avg_trust_score"] = round(result.get("avg_trust_score") or 0, 1)
        result["avg_confidence"] = round(result.get("avg_confidence") or 0, 3)
        return result
