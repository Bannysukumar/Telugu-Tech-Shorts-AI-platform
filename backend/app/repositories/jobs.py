from datetime import datetime, timedelta, timezone
from typing import Any

from pymongo import ReturnDocument

from app.repositories.base import BaseRepository
from app.utils.time import utcnow


class JobRepository(BaseRepository):
    collection_name = "jobs"

    async def list_jobs(self, query: dict[str, Any], skip: int, limit: int):
        cursor = self.collection.find(query).sort("created_at", -1).skip(skip).limit(limit)
        items = await cursor.to_list(length=limit)
        total = await self.collection.count_documents(query)
        return items, total

    async def claim_next(self, worker_id: str, timeout_seconds: int) -> dict[str, Any] | None:
        now = utcnow()
        stale_before = now - timedelta(seconds=min(90, timeout_seconds))
        query = {
            "$or": [
                {"status": "queued"},
                {
                    "status": "running",
                    "heartbeat_at": {"$lt": stale_before},
                },
            ]
        }
        update = {
            "$set": {
                "status": "running",
                "worker_id": worker_id,
                "started_at": now,
                "heartbeat_at": now,
                "updated_at": now,
            },
            "$inc": {"attempts": 1},
        }
        return await self.collection.find_one_and_update(
            query,
            update,
            sort=[("created_at", 1)],
            return_document=ReturnDocument.AFTER,
        )

    async def heartbeat(self, job_id, progress: int | None = None, stage: str | None = None) -> None:
        updates: dict[str, Any] = {"heartbeat_at": utcnow(), "updated_at": utcnow()}
        if progress is not None:
            updates["progress"] = progress
        if stage is not None:
            updates["current_stage"] = stage
        await self.collection.update_one({"_id": job_id}, {"$set": updates})

    async def find_active_for_video(self, video_id) -> dict[str, Any] | None:
        return await self.collection.find_one(
            {"video_id": video_id, "status": {"$in": ["queued", "running"]}}
        )
