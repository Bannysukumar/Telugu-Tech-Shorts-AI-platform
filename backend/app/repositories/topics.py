from typing import Any

from app.repositories.base import BaseRepository


class TopicRepository(BaseRepository):
    collection_name = "topics"

    async def find_by_hash(self, topic_hash: str):
        return await self.collection.find_one({"topic_hash": topic_hash})

    async def list_topics(self, query: dict[str, Any], skip: int, limit: int):
        cursor = self.collection.find(query).sort("created_at", -1).skip(skip).limit(limit)
        items = await cursor.to_list(length=limit)
        total = await self.collection.count_documents(query)
        return items, total

    async def unused_topics(self, extra_query: dict[str, Any] | None = None):
        query = {"enabled": {"$ne": False}, "is_used": False}
        if extra_query:
            query.update(extra_query)
        return await self.collection.find(query).to_list(length=5000)

    async def reset_usage(self) -> int:
        result = await self.collection.update_many(
            {"enabled": {"$ne": False}},
            {"$set": {"is_used": False}},
        )
        return result.modified_count
