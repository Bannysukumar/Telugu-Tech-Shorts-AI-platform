from app.repositories.base import BaseRepository


class UserRepository(BaseRepository):
    collection_name = "users"

    async def find_by_email(self, email: str):
        return await self.collection.find_one({"email": email.lower().strip()})
