from app.repositories.base import BaseRepository


class YouTubeAccountRepository(BaseRepository):
    collection_name = "youtube_accounts"

    async def get_active(self):
        return await self.collection.find_one({"connected": True})

    async def get_any(self):
        return await self.collection.find_one({})
