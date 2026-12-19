import secrets

from fastapi import APIRouter, Depends, Query
from fastapi.responses import RedirectResponse

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.database.mongo import get_database
from app.services.activity import log_activity
from app.utils.time import utcnow
from app.youtube.client import YouTubeServiceClient

router = APIRouter(prefix="/youtube", tags=["youtube"])


@router.get("/status")
async def youtube_status(user=Depends(get_current_user)):
    return await YouTubeServiceClient().status()


@router.post("/connect")
async def youtube_connect(user=Depends(get_current_user)):
    state = secrets.token_urlsafe(24)
    db = get_database()
    url, code_verifier = YouTubeServiceClient().authorization_url(state)
    await db.oauth_states.insert_one(
        {"state": state, "user_id": user["_id"], "code_verifier": code_verifier, "created_at": utcnow()}
    )
    return {"authorization_url": url}


@router.get("/callback")
async def youtube_callback(code: str = Query(...), state: str = Query(...)):
    db = get_database()
    stored = await db.oauth_states.find_one({"state": state})
    if not stored:
        return RedirectResponse(url=f"{get_settings().public_base_url}/youtube?error=invalid_state")
    await db.oauth_states.delete_one({"_id": stored["_id"]})
    result = await YouTubeServiceClient().exchange_code(code, stored.get("code_verifier"))
    await log_activity("youtube_connected", f"Connected channel {result['channel_name']}", user_id=stored.get("user_id"), entity_type="youtube")
    return RedirectResponse(url=f"{get_settings().public_base_url}/youtube?connected=1")


@router.post("/disconnect")
async def youtube_disconnect(user=Depends(get_current_user)):
    await YouTubeServiceClient().disconnect()
    await log_activity("youtube_disconnected", "Disconnected YouTube channel", user_id=user["_id"], entity_type="youtube")
    return {"message": "YouTube disconnected"}


@router.get("/channel")
async def youtube_channel(user=Depends(get_current_user)):
    status = await YouTubeServiceClient().status()
    return status.get("channel") or {}
