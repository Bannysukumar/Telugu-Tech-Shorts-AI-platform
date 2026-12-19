from typing import Any

from app.repositories.base import BaseRepository


class ActivityRepository(BaseRepository):
    collection_name = "activity_logs"

    async def list_logs(self, query: dict[str, Any], skip: int, limit: int):
        cursor = self.collection.find(query).sort("created_at", -1).skip(skip).limit(limit)
        items = await cursor.to_list(length=limit)
        total = await self.collection.count_documents(query)
        return items, total
