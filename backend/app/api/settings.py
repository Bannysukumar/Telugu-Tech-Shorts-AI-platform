from fastapi import APIRouter, Depends

from app.api.deps import require_admin
from app.schemas.settings import SettingsUpdateRequest
from app.services.activity import log_activity
from app.services.settings_service import SettingsService
from app.utils.files import disk_usage, storage_root
from datetime import timedelta
from app.utils.time import utcnow
from app.database.mongo import get_database
from app.utils.files import delete_if_exists

router = APIRouter(prefix="/settings", tags=["settings"])


@router.get("")
async def get_settings_api(user=Depends(require_admin)):
    return await SettingsService().get_public_settings()


@router.put("")
async def update_settings_api(payload: SettingsUpdateRequest, user=Depends(require_admin)):
    result = await SettingsService().update_settings(payload.values)
    await log_activity("settings_changed", "Application settings updated", user_id=user["_id"], entity_type="settings")
    return result


@router.get("/storage")
async def storage_stats(user=Depends(require_admin)):
    return disk_usage()


@router.post("/storage/cleanup")
async def cleanup_storage(user=Depends(require_admin)):
    settings = await SettingsService().get_public_settings()
    retention_days = int(settings.get("retention_days") or 90)
    cutoff = utcnow() - timedelta(days=retention_days)
    db = get_database()
    removed = 0
    cursor = db.videos.find({"created_at": {"$lt": cutoff}, "publishing_status": {"$ne": "published"}})
    async for video in cursor:
        for key in ("video_path", "audio_path", "subtitle_path", "thumbnail_path"):
            delete_if_exists(video.get(key))
        removed += 1
    temp_dir = storage_root() / "temp"
    for path in temp_dir.glob("*"):
        if path.is_file():
            path.unlink()
    return {"removed_records_assets": removed, "retention_days": retention_days}
