from fastapi import APIRouter

from app.ai.ollama_client import OllamaClient
from app.database.mongo import get_client, get_database

router = APIRouter(tags=["system"])


@router.get("/health")
async def health():
    return {"status": "ok", "service": "telugu-tech-shorts-ai"}


@router.get("/ready")
async def ready():
    client = get_client()
    await client.admin.command("ping")
    db = get_database()
    await db.command("ping")
    ollama = await OllamaClient().health()
    return {"status": "ready", "mongodb": True, "ollama": ollama}
