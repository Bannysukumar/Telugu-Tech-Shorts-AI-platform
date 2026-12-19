from datetime import datetime
from typing import Any

from app.repositories.base import BaseRepository


class VideoRepository(BaseRepository):
    collection_name = "videos"

    async def list_videos(
        self,
        *,
        query: dict[str, Any],
        skip: int,
        limit: int,
        sort_field: str = "created_at",
        sort_dir: int = -1,
    ):
        cursor = self.collection.find(query).sort(sort_field, sort_dir).skip(skip).limit(limit)
        items = await cursor.to_list(length=limit)
        total = await self.collection.count_documents(query)
        return items, total

    async def count(self, query: dict[str, Any] | None = None) -> int:
        return await self.collection.count_documents(query or {})

    async def recent(self, limit: int = 8):
        return await self.collection.find({}).sort("created_at", -1).limit(limit).to_list(length=limit)

    async def upcoming_scheduled(self, now: datetime, limit: int = 3):
        return (
            await self.collection.find(
                {
                    "publishing_status": "scheduled",
                    "scheduled_publish_at": {"$gte": now},
                }
            )
            .sort("scheduled_publish_at", 1)
            .limit(limit)
            .to_list(length=limit)
        )
