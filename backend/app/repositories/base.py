from typing import Any

from pymongo.asynchronous.database import AsyncDatabase

from app.database.mongo import get_database


class BaseRepository:
    collection_name: str

    def __init__(self, db: AsyncDatabase | None = None):
        self.db = db if db is not None else get_database()
        self.collection = self.db[self.collection_name]

    async def find_by_id(self, oid) -> dict[str, Any] | None:
        return await self.collection.find_one({"_id": oid})

    async def insert(self, document: dict[str, Any]) -> dict[str, Any]:
        result = await self.collection.insert_one(document)
        document["_id"] = result.inserted_id
        return document

    async def update_by_id(self, oid, updates: dict[str, Any]) -> dict[str, Any] | None:
        await self.collection.update_one({"_id": oid}, {"$set": updates})
        return await self.find_by_id(oid)

    async def delete_by_id(self, oid) -> bool:
        result = await self.collection.delete_one({"_id": oid})
        return result.deleted_count == 1
