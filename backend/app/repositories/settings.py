from app.repositories.base import BaseRepository
from app.utils.time import utcnow


class SettingsRepository(BaseRepository):
    collection_name = "settings"

    async def get_all_map(self) -> dict:
        docs = await self.collection.find({}).to_list(length=500)
        return {doc["key"]: doc.get("value") for doc in docs}

    async def upsert(self, key: str, value) -> None:
        await self.collection.update_one(
            {"key": key},
            {"$set": {"key": key, "value": value, "updated_at": utcnow()}},
            upsert=True,
        )
