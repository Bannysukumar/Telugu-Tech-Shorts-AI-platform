from typing import Any, Optional

from bson import ObjectId

from app.core.config import get_settings
from app.core.exceptions import ConflictError, NotFoundError
from app.repositories.jobs import JobRepository
from app.utils.ids import parse_object_id
from app.utils.serialization import serialize_document
from app.utils.time import utcnow


class JobService:
    def __init__(self):
        self.jobs = JobRepository()
        self.settings = get_settings()

    async def enqueue(
        self,
        *,
        job_type: str,
        video_id,
        payload: Optional[dict[str, Any]] = None,
        dedupe_key: Optional[str] = None,
        max_attempts: Optional[int] = None,
    ) -> dict:
        if dedupe_key:
            existing = await self.jobs.collection.find_one({"dedupe_key": dedupe_key, "status": {"$in": ["queued", "running"]}})
            if existing:
                return serialize_document(existing)
        active = await self.jobs.find_active_for_video(video_id)
        if active and job_type not in {"upload_video", "retry_upload"}:
            raise ConflictError("A job is already running for this video")
        now = utcnow()
        doc = {
            "job_type": job_type,
            "video_id": video_id,
            "status": "queued",
            "progress": 0,
            "current_stage": "PENDING",
            "attempts": 0,
            "max_attempts": max_attempts or self.settings.job_max_attempts,
            "payload": payload or {},
            "dedupe_key": dedupe_key,
            "started_at": None,
            "completed_at": None,
            "error_message": None,
            "logs": [],
            "created_at": now,
            "updated_at": now,
        }
        saved = await self.jobs.insert(doc)
        return serialize_document(saved)

    async def get(self, job_id: str) -> dict:
        job = await self.jobs.find_by_id(parse_object_id(job_id, "job_id"))
        if not job:
            raise NotFoundError("Job not found")
        return serialize_document(job)

    async def list_jobs(self, page: int, page_size: int, status: Optional[str] = None):
        query = {"status": status} if status else {}
        items, total = await self.jobs.list_jobs(query, (page - 1) * page_size, page_size)
        return {
            "items": [serialize_document(item) for item in items],
            "total": total,
            "page": page,
            "page_size": page_size,
            "pages": max(1, (total + page_size - 1) // page_size),
        }

    async def append_log(self, job_id, message: str) -> None:
        await self.jobs.collection.update_one(
            {"_id": job_id},
            {"$push": {"logs": {"at": utcnow(), "message": message}}, "$set": {"updated_at": utcnow()}},
        )
