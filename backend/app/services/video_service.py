from datetime import datetime, timezone
from typing import Any, Optional

from app.core.exceptions import AppError, NotFoundError
from app.repositories.categories import CategoryRepository
from app.repositories.topics import TopicRepository
from app.repositories.videos import VideoRepository
from app.services.job_service import JobService
from app.services.topic_service import TopicService
from app.utils.files import delete_if_exists, file_exists, relative_storage_path, resolve_stored_path
from app.utils.ids import parse_object_id
from app.utils.serialization import serialize_document, serialize_value
from app.utils.time import utcnow


def public_video(doc: dict[str, Any], active_job: dict[str, Any] | None = None) -> dict[str, Any]:
    data = serialize_document(doc) or {}
    data["has_video"] = file_exists(doc.get("video_path"))
    data["has_audio"] = file_exists(doc.get("audio_path"))
    data["has_subtitles"] = file_exists(doc.get("subtitle_path"))
    data["has_thumbnail"] = file_exists(doc.get("thumbnail_path"))
    data["stream_url"] = f"/api/v1/videos/{data['id']}/stream" if data["has_video"] else None
    data["thumbnail_url"] = f"/api/v1/videos/{data['id']}/thumbnail" if data["has_thumbnail"] else None
    data["download_url"] = f"/api/v1/videos/{data['id']}/download" if data["has_video"] else None
    if data.get("generation_progress") is None and active_job and active_job.get("progress") is not None:
        data["generation_progress"] = active_job.get("progress")
    if active_job:
        data["active_job"] = {
            "id": str(active_job.get("_id") or active_job.get("id") or ""),
            "job_type": active_job.get("job_type"),
            "status": active_job.get("status"),
            "progress": active_job.get("progress"),
            "current_stage": active_job.get("current_stage"),
            "attempts": active_job.get("attempts"),
            "max_attempts": active_job.get("max_attempts"),
            "error_message": active_job.get("error_message"),
            "updated_at": serialize_value(active_job.get("updated_at")),
        }
        if not data.get("current_stage") and active_job.get("current_stage"):
            data["current_stage"] = active_job.get("current_stage")
        if data.get("generation_progress") is None:
            data["generation_progress"] = active_job.get("progress")
    for secret in ("video_path", "audio_path", "subtitle_path", "thumbnail_path", "script_path"):
        data.pop(secret, None)
    return data


class VideoService:
    def __init__(self):
        self.videos = VideoRepository()
        self.topics = TopicRepository()
        self.categories = CategoryRepository()
        self.topic_service = TopicService()
        self.jobs = JobService()

    async def list_videos(self, params) -> dict:
        query: dict[str, Any] = {}
        if params.search:
            query["$or"] = [
                {"title": {"$regex": params.search, "$options": "i"}},
                {"topic": {"$regex": params.search, "$options": "i"}},
                {"description": {"$regex": params.search, "$options": "i"}},
            ]
        if params.category:
            query["category"] = params.category
        if params.generation_status:
            statuses = [part.strip() for part in str(params.generation_status).split(",") if part.strip()]
            query["generation_status"] = statuses[0] if len(statuses) == 1 else {"$in": statuses}
        if params.publishing_status:
            statuses = [part.strip() for part in str(params.publishing_status).split(",") if part.strip()]
            query["publishing_status"] = statuses[0] if len(statuses) == 1 else {"$in": statuses}
        sort_field = params.sort_by if params.sort_by in {"created_at", "title", "duration", "scheduled_publish_at"} else "created_at"
        sort_dir = -1 if params.sort_dir != "asc" else 1
        items, total = await self.videos.list_videos(
            query=query,
            skip=(params.page - 1) * params.page_size,
            limit=params.page_size,
            sort_field=sort_field,
            sort_dir=sort_dir,
        )
        jobs_by_video = await self._active_jobs_for_videos([item["_id"] for item in items])
        return {
            "items": [public_video(item, jobs_by_video.get(str(item["_id"]))) for item in items],
            "total": total,
            "page": params.page,
            "page_size": params.page_size,
            "pages": max(1, (total + params.page_size - 1) // params.page_size),
        }

    async def _active_jobs_for_videos(self, video_ids: list) -> dict[str, dict]:
        if not video_ids:
            return {}
        cursor = self.jobs.jobs.collection.find(
            {
                "video_id": {"$in": video_ids},
                "status": {"$in": ["queued", "running"]},
            }
        ).sort("updated_at", -1)
        mapping: dict[str, dict] = {}
        async for job in cursor:
            key = str(job.get("video_id"))
            if key not in mapping:
                mapping[key] = job
        return mapping

    async def get_video(self, video_id: str, include_script: bool = True) -> dict:
        doc = await self.videos.find_by_id(parse_object_id(video_id))
        if not doc:
            raise NotFoundError("Video not found")
        jobs = await self._active_jobs_for_videos([doc["_id"]])
        data = public_video(doc, jobs.get(str(doc["_id"])))
        if include_script:
            data["script"] = doc.get("script")
            data["description"] = doc.get("description")
            data["hashtags"] = doc.get("hashtags") or []
        return data

    async def create_generation_job(self, payload, user_id: Optional[str] = None) -> dict:
        if payload.duration_seconds not in {30, 45, 60}:
            raise AppError("Duration must be 30, 45, or 60 seconds", status_code=422)
        if payload.difficulty not in {"beginner", "intermediate", "advanced"}:
            raise AppError("Invalid difficulty", status_code=422)
        category = await self.categories.find_by_name(payload.category)
        if not category:
            raise NotFoundError("Category not found")

        topic_doc = None
        topic_title = (payload.topic or "").strip()
        if payload.auto_select_topic or not topic_title:
            selected_category = category["name"]
            topic_doc = await self.topic_service.select_topic(category_name=selected_category, difficulty=payload.difficulty)
            topic_title = topic_doc["title"]
        else:
            topic_doc = await self.topics.find_by_hash(__import__("app.utils.text", fromlist=["topic_hash"]).topic_hash(topic_title))

        now = utcnow()
        scheduled = payload.scheduled_publish_at
        if payload.action == "schedule":
            if not scheduled:
                raise AppError("scheduled_publish_at is required", status_code=422)
            from app.utils.time import ensure_utc

            scheduled = ensure_utc(scheduled)
            assert scheduled is not None
            if scheduled <= now:
                raise AppError("Scheduled time must be in the future", status_code=422)

        from app.utils.text import topic_hash

        video = {
            "topic_id": topic_doc["_id"] if topic_doc else None,
            "title": topic_title,
            "topic": topic_title,
            "topic_hash": topic_hash(topic_title),
            "category": category["name"],
            "difficulty": payload.difficulty,
            "language": "te",
            "script": None,
            "description": "",
            "hashtags": [],
            "thumbnail_path": None,
            "video_path": None,
            "audio_path": None,
            "subtitle_path": None,
            "script_path": None,
            "duration": payload.duration_seconds,
            "width": 1080,
            "height": 1920,
            "fps": 30,
            "generation_status": "pending",
            "publishing_status": "draft",
            "youtube_video_id": None,
            "youtube_url": None,
            "scheduled_publish_at": scheduled,
            "published_at": None,
            "error_message": None,
            "retry_count": 0,
            "animation_template": payload.animation_template,
            "voice": payload.voice,
            "enable_subtitles": payload.enable_subtitles,
            "generate_thumbnail": payload.generate_thumbnail,
            "include_code_example": payload.include_code_example,
            "requested_action": payload.action,
            "created_by": user_id,
            "created_at": now,
            "updated_at": now,
        }
        saved = await self.videos.insert(video)
        if topic_doc:
            await self.topic_service.mark_used(topic_doc, saved["_id"])
        job = await self.jobs.enqueue(
            job_type="generate_video",
            video_id=saved["_id"],
            payload={"action": payload.action},
            dedupe_key=f"generate:{saved['_id']}",
        )
        return {"video": public_video(saved), "job": job}

    async def update_metadata(self, video_id: str, payload) -> dict:
        oid = parse_object_id(video_id)
        existing = await self.videos.find_by_id(oid)
        if not existing:
            raise NotFoundError("Video not found")
        updates = payload.model_dump(exclude_unset=True)
        updates["updated_at"] = utcnow()
        saved = await self.videos.update_by_id(oid, updates)
        return public_video(saved)

    async def delete_local_assets(self, video_id: str) -> dict:
        oid = parse_object_id(video_id)
        existing = await self.videos.find_by_id(oid)
        if not existing:
            raise NotFoundError("Video not found")
        for key in ("video_path", "audio_path", "subtitle_path", "thumbnail_path", "script_path"):
            delete_if_exists(existing.get(key))
        saved = await self.videos.update_by_id(
            oid,
            {
                "video_path": None,
                "audio_path": None,
                "subtitle_path": None,
                "thumbnail_path": None,
                "updated_at": utcnow(),
            },
        )
        return public_video(saved)

    async def delete_record(self, video_id: str, delete_remote: bool = False) -> None:
        if delete_remote:
            raise AppError(
                "Remote YouTube deletion is a separate explicit action and is not performed by local delete.",
                status_code=400,
                code="remote_delete_separate",
            )
        await self.delete_local_assets(video_id)
        await self.videos.delete_by_id(parse_object_id(video_id))

    async def enqueue_regeneration(self, video_id: str, job_type: str) -> dict:
        oid = parse_object_id(video_id)
        video = await self.videos.find_by_id(oid)
        if not video:
            raise NotFoundError("Video not found")
        await self.videos.update_by_id(oid, {"generation_status": "pending", "error_message": None, "updated_at": utcnow()})
        return await self.jobs.enqueue(job_type=job_type, video_id=oid, dedupe_key=f"{job_type}:{oid}:{utcnow().timestamp()}")

    async def schedule(self, video_id: str, when: datetime) -> dict:
        from app.utils.time import ensure_utc

        when = ensure_utc(when)
        assert when is not None
        if when <= utcnow():
            raise AppError("Scheduled time must be in the future", status_code=422)
        oid = parse_object_id(video_id)
        video = await self.videos.find_by_id(oid)
        if not video:
            raise NotFoundError("Video not found")
        if video.get("generation_status") != "completed":
            raise AppError("Video must finish generation before scheduling", status_code=409)
        saved = await self.videos.update_by_id(
            oid,
            {"scheduled_publish_at": when, "publishing_status": "scheduled", "updated_at": utcnow()},
        )
        job = await self.jobs.enqueue(job_type="upload_video", video_id=oid, payload={"mode": "schedule"}, dedupe_key=f"upload:{oid}")
        return {"video": public_video(saved), "job": job}

    async def publish_now(self, video_id: str) -> dict:
        oid = parse_object_id(video_id)
        video = await self.videos.find_by_id(oid)
        if not video:
            raise NotFoundError("Video not found")
        if video.get("generation_status") != "completed":
            raise AppError("Video must finish generation before publishing", status_code=409)
        job = await self.jobs.enqueue(job_type="upload_video", video_id=oid, payload={"mode": "publish"}, dedupe_key=f"upload:{oid}")
        return {"job": job}

    async def retry_upload(self, video_id: str) -> dict:
        oid = parse_object_id(video_id)
        video = await self.videos.find_by_id(oid)
        if not video:
            raise NotFoundError("Video not found")
        await self.videos.update_by_id(oid, {"publishing_status": "draft", "error_message": None, "updated_at": utcnow()})
        job = await self.jobs.enqueue(job_type="retry_upload", video_id=oid, payload={"mode": "retry"}, dedupe_key=f"retry-upload:{oid}:{video.get('retry_count', 0)}")
        return {"job": job}

    async def media_path(self, video_id: str, kind: str):
        video = await self.videos.find_by_id(parse_object_id(video_id))
        if not video:
            raise NotFoundError("Video not found")
        key = {
            "video": "video_path",
            "audio": "audio_path",
            "subtitles": "subtitle_path",
            "thumbnail": "thumbnail_path",
        }[kind]
        path_value = video.get(key)
        if not path_value or not file_exists(path_value):
            raise NotFoundError("Requested media file is not available")
        return resolve_stored_path(path_value), video
