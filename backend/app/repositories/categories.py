from app.repositories.base import BaseRepository


class CategoryRepository(BaseRepository):
    collection_name = "categories"

    async def list_all(self, enabled_only: bool = False):
        query = {"enabled": True} if enabled_only else {}
        return await self.collection.find(query).sort("priority", -1).to_list(length=200)

    async def find_by_name(self, name: str):
        return await self.collection.find_one({"name": name})
