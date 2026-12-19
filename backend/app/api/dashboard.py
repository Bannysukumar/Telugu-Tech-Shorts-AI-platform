from fastapi import APIRouter, Depends

from app.api.deps import get_current_user
from app.database.mongo import get_database
from app.repositories.videos import VideoRepository
from app.services.analytics_service import AnalyticsService
from app.services.video_service import public_video
from app.utils.serialization import serialize_document
from app.utils.time import utcnow

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/stats")
async def stats(user=Depends(get_current_user)):
    return await AnalyticsService().dashboard_stats()


@router.get("/charts")
async def charts(user=Depends(get_current_user)):
    return await AnalyticsService().charts()


@router.get("/recent-videos")
async def recent_videos(user=Depends(get_current_user)):
    items = await VideoRepository().recent(8)
    return {"items": [public_video(item) for item in items]}


@router.get("/upcoming")
async def upcoming(user=Depends(get_current_user)):
    items = await VideoRepository().upcoming_scheduled(utcnow(), 3)
    return {"items": [public_video(item) for item in items]}


@router.get("/worker-status")
async def worker_status(user=Depends(get_current_user)):
    db = get_database()
    workers = await db.worker_status.find({}).to_list(length=20)
    queued = await db.jobs.count_documents({"status": "queued"})
    running = await db.jobs.count_documents({"status": "running"})
    return {
        "workers": [serialize_document(item) for item in workers],
        "queued_jobs": queued,
        "running_jobs": running,
    }
