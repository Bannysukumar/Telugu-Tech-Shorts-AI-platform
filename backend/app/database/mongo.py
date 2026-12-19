from typing import Optional

from pymongo import AsyncMongoClient
from pymongo.asynchronous.database import AsyncDatabase

from app.core.config import get_settings

_client: Optional[AsyncMongoClient] = None
_database: Optional[AsyncDatabase] = None


async def connect_mongo() -> AsyncDatabase:
    global _client, _database
    settings = get_settings()
    if _client is not None:
        try:
            await _client.admin.command("ping")
            assert _database is not None
            return _database
        except Exception:
            try:
                await _client.close()
            except Exception:
                pass
            _client = None
            _database = None
    _client = AsyncMongoClient(settings.mongodb_uri, serverSelectionTimeoutMS=8000, uuidRepresentation="standard")
    _database = _client[settings.mongo_database]
    await _client.admin.command("ping")
    return _database


async def close_mongo() -> None:
    global _client, _database
    if _client is not None:
        try:
            await _client.close()
        except Exception:
            pass
    _client = None
    _database = None


def get_database() -> AsyncDatabase:
    if _database is None:
        raise RuntimeError("MongoDB is not connected")
    return _database


def get_client() -> AsyncMongoClient:
    if _client is None:
        raise RuntimeError("MongoDB is not connected")
    return _client
