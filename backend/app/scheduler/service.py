from datetime import datetime
from zoneinfo import ZoneInfo

from app.database.mongo import get_database
from app.growth.cycle import AutonomousCycle
from app.repositories.categories import CategoryRepository
from app.schemas.video import GenerateVideoRequest
from app.services.settings_service import SettingsService
from app.services.topic_service import TopicService
from app.services.video_service import VideoService
from app.utils.time import utcnow


def _duration(value) -> int:
    try:
        duration = int(value or 45)
    except (TypeError, ValueError):
        duration = 45
    return duration if duration in {30, 45, 60} else 45


class SchedulerService:
    def __init__(self):
        self.db = get_database()
        self.settings = SettingsService()
        self.topics = TopicService()
        self.videos = VideoService()
        self.categories = CategoryRepository()

    def _cycle(self) -> AutonomousCycle:
        def youtube_factory():
            from app.youtube.client import YouTubeServiceClient

            return YouTubeServiceClient()

        return AutonomousCycle(self.db, self.settings, self.topics, youtube_client_factory=youtube_factory)

    async def get_state(self) -> dict:
        state = await self.db.scheduler_state.find_one({}) or {"enabled": True, "paused": False}
        publish_times = await self.settings.get_value("publish_times", ["09:00", "14:00", "20:00"])
        return {
            "enabled": bool(await self.settings.get_value("scheduler_enabled", True)) and not state.get("paused", False),
            "paused": bool(state.get("paused", False)),
            "daily_video_count": int(await self.settings.get_value("daily_video_count", 3) or 3),
            "publish_times": publish_times,
            "generate_lead_minutes": int(await self.settings.get_value("generate_lead_minutes", 240) or 240),
            "publish_safety_buffer_minutes": int(await self.settings.get_value("publish_safety_buffer_minutes", 30) or 30),
            "autonomous_enabled": bool(await self.settings.get_value("growth_autonomous_enabled", True)),
            "timezone": await self.settings.get_value("timezone", "Asia/Kolkata"),
        }

    async def update_state(self, payload) -> dict:
        data = payload.model_dump(exclude_unset=True)
        mapping = {
            "enabled": "scheduler_enabled",
            "daily_video_count": "daily_video_count",
            "publish_times": "publish_times",
            "generate_lead_minutes": "generate_lead_minutes",
            "timezone": "timezone",
        }
        for field, key in mapping.items():
            if field in data and data[field] is not None:
                await self.settings.repo.upsert(key, data[field])
        if "enabled" in data:
            await self.db.scheduler_state.update_one({}, {"$set": {"enabled": data["enabled"], "updated_at": utcnow()}}, upsert=True)
        return await self.get_state()

    async def pause(self) -> dict:
        await self.db.scheduler_state.update_one({}, {"$set": {"paused": True, "updated_at": utcnow()}}, upsert=True)
        return await self.get_state()

    async def resume(self) -> dict:
        await self.db.scheduler_state.update_one({}, {"$set": {"paused": False, "enabled": True, "updated_at": utcnow()}}, upsert=True)
        await self.settings.repo.upsert("scheduler_enabled", True)
        return await self.get_state()

    async def history(self, limit: int = 50) -> list[dict]:
        items = await self.db.schedule_executions.find({}).sort("created_at", -1).limit(limit).to_list(length=limit)
        for item in items:
            item["id"] = str(item.pop("_id"))
            if item.get("video_id"):
                item["video_id"] = str(item["video_id"])
            if item.get("job_id"):
                item["job_id"] = str(item["job_id"])
        return items

    def _age_seconds(self, value) -> float | None:
        if not value:
            return None
        now = utcnow()
        if getattr(value, "tzinfo", None) is None:
            value = value.replace(tzinfo=now.tzinfo)
        return (now - value).total_seconds()

    async def _maybe_research(self) -> None:
        freq = int(await self.settings.get_value("growth_research_frequency_minutes", 360) or 360)
        last = await self.db.optimization_history.find_one({"kind": "topic_discovery"}, sort=[("created_at", -1)])
        age = self._age_seconds((last or {}).get("created_at"))
        if age is not None and age < freq * 60:
            return
        await self._cycle().discover_and_ingest()

    async def _maybe_learn(self) -> None:
        last = await self.db.optimization_history.find_one({"kind": "learning_update"}, sort=[("created_at", -1)])
        age = self._age_seconds((last or {}).get("created_at"))
        if age is not None and age < 6 * 3600:
            return
        await self._cycle().learn()

    async def _schedule_ready_drafts(self, state: dict) -> list[dict]:
        """Any finished Short still in draft gets the next free IST slot + upload job."""
        from app.growth.publishing import next_available_publish_slot

        if bool(await self.settings.get_value("growth_manual_approval_mode", False)):
            return []
        ready = await self.db.videos.find(
            {
                "generation_status": "completed",
                "publishing_status": {"$in": ["draft", "ready", "private", "pending", None]},
                "youtube_video_id": None,
                "video_path": {"$ne": None},
            }
        ).sort("created_at", 1).to_list(length=5)
        scheduled = []
        for video in ready:
            slot = await next_available_publish_slot(
                self.db,
                timezone_name=state["timezone"] or "Asia/Kolkata",
                publish_times=state.get("publish_times") or ["09:00", "14:00", "20:00"],
                daily_count=state["daily_video_count"],
                safety_buffer_minutes=state.get("publish_safety_buffer_minutes") or 30,
                generate_lead_minutes=state.get("generate_lead_minutes") or 240,
                exclude_video_id=video["_id"],
            )
            if not slot:
                break
            publish_at = slot["publish_at"]
            await self.db.videos.update_one(
                {"_id": video["_id"]},
                {
                    "$set": {
                        "scheduled_publish_at": publish_at,
                        "requested_action": "schedule",
                        "publishing_status": "scheduled",
                        "publish_slot": slot.get("slot"),
                        "publish_slot_key": slot.get("slot_key"),
                        "updated_at": utcnow(),
                    }
                },
            )
            await self.db.generation_deadlines.update_one(
                {"slot_key": slot["slot_key"]},
                {
                    "$set": {
                        **slot,
                        "status": "scheduled",
                        "video_id": video["_id"],
                        "updated_at": utcnow(),
                    },
                    "$setOnInsert": {"created_at": utcnow()},
                },
                upsert=True,
            )
            try:
                await self.videos.jobs.enqueue(
                    job_type="upload_video",
                    video_id=video["_id"],
                    payload={"mode": "schedule", "action": "schedule"},
                    dedupe_key=f"upload:{video['_id']}:auto-slot",
                )
            except Exception:
                pass
            scheduled.append({"video_id": str(video["_id"]), "slot": slot.get("slot"), "publish_at": publish_at.isoformat()})
        return scheduled

    async def _flush_pending_youtube_uploads(self) -> list[dict]:
        """Push locally-scheduled Shorts to YouTube once the channel is connected."""
        from app.youtube.client import YouTubeServiceClient

        status = await YouTubeServiceClient().status()
        if not status.get("connected"):
            return []

        cursor = self.db.videos.find(
            {
                "publishing_status": "scheduled",
                "generation_status": "completed",
                "$or": [{"youtube_video_id": None}, {"youtube_video_id": {"$exists": False}}, {"youtube_video_id": ""}],
            }
        ).limit(5)
        flushed: list[dict] = []
        async for video in cursor:
            active = await self.db.jobs.find_one(
                {
                    "video_id": video["_id"],
                    "job_type": {"$in": ["upload_video", "retry_upload"]},
                    "status": {"$in": ["queued", "running"]},
                }
            )
            if active:
                continue
            try:
                job = await self.videos.jobs.enqueue(
                    job_type="retry_upload",
                    video_id=video["_id"],
                    payload={"mode": "schedule", "action": "flush_pending"},
                    dedupe_key=f"flush-upload:{video['_id']}:{int(utcnow().timestamp()) // 300}",
                )
                flushed.append({"video_id": str(video["_id"]), "job_id": str(job.get("_id") or job.get("id") or "")})
            except Exception:
                continue
        return flushed

    async def tick(self) -> list[dict]:
        state = await self.get_state()
        if not state["enabled"]:
            return []
        if not state.get("autonomous_enabled", True):
            return []

        # Always try to finish uploads that were deferred while YouTube was disconnected.
        await self._flush_pending_youtube_uploads()

        await self._maybe_research()
        await self._maybe_learn()
        deadlines = await self._cycle().plan_deadlines()
        # Finish the loop for videos that already rendered but were never booked.
        await self._schedule_ready_drafts(state)

        tz = ZoneInfo(state["timezone"] or "Asia/Kolkata")
        now_local = datetime.now(tz)
        day = now_local.date().isoformat()
        started_today = await self.db.schedule_executions.count_documents(
            {"day": day, "status": {"$in": ["queued", "running", "published", "completed", "scheduled"]}}
        )
        if started_today >= state["daily_video_count"]:
            return []

        busy_job = await self.db.jobs.find_one({"status": {"$in": ["queued", "running"]}})
        busy_video = await self.db.videos.find_one({"generation_status": {"$in": ["pending", "processing"]}})
        if busy_job or busy_video:
            return []

        # Prefer the nearest deadline that should start now; else keep a backup ready.
        due = [item for item in deadlines if item.get("should_start_now")]
        backup_target = int(await self.settings.get_value("growth_backup_ready_target", 1) or 1)
        ready_backup = await self.db.videos.count_documents(
            {"generation_status": "completed", "publishing_status": {"$in": ["draft", "ready", "private", None, "pending"]}}
        )
        if not due and ready_backup >= backup_target:
            return []
        target = due[0] if due else (deadlines[0] if deadlines and ready_backup < backup_target else None)
        if not target:
            # No planned slots left today — still generate if under daily cap and before last slot + lead.
            target = {
                "slot_key": f"{day}|auto|{started_today + 1}",
                "day": day,
                "slot": "auto",
                "publish_at": None,
                "provisional": True,
            }

        try:
            topic = await self._cycle().select_best_opportunity()
        except Exception:
            topic = await self.topics.select_best_topic()

        manual_approval = bool(await self.settings.get_value("growth_manual_approval_mode", False))
        if manual_approval:
            action = "save"
            scheduled_at = None
        else:
            # Always book a real future IST slot (never publish-now from the scheduler).
            from app.growth.publishing import next_available_publish_slot

            if not target.get("publish_at"):
                slot = await next_available_publish_slot(
                    self.db,
                    timezone_name=state["timezone"] or "Asia/Kolkata",
                    publish_times=state.get("publish_times") or ["09:00", "14:00", "20:00"],
                    daily_count=state["daily_video_count"],
                    safety_buffer_minutes=state.get("publish_safety_buffer_minutes") or 30,
                    generate_lead_minutes=state.get("generate_lead_minutes") or 240,
                )
                if slot:
                    target = {**target, **slot}
            action = "schedule" if target.get("publish_at") else "save"
            scheduled_at = target.get("publish_at")

        enable_subtitles = bool(await self.settings.get_value("subtitles_enabled", True))
        request = GenerateVideoRequest(
            topic=topic["title"],
            auto_select_topic=False,
            category=topic.get("category_name") or topic.get("category"),
            difficulty=topic.get("difficulty") or "beginner",
            duration_seconds=_duration(await self.settings.get_value("default_duration_seconds", 45)),
            animation_template=str(await self.settings.get_value("animation_template", "educational_cards")),
            enable_subtitles=enable_subtitles,
            generate_thumbnail=True,
            include_code_example=True,
            action=action,
            scheduled_publish_at=scheduled_at,
        )
        slot_key = target["slot_key"]
        try:
            result = await self.videos.create_generation_job(request)
            await self.db.schedule_executions.insert_one(
                {
                    "slot_key": slot_key,
                    "day": day,
                    "slot": target.get("slot"),
                    "topic": topic["title"],
                    "category": topic.get("category_name"),
                    "selection_score": topic.get("selection_score"),
                    "selection_reason": topic.get("selection_reason"),
                    "video_id": result["video"]["id"],
                    "job_id": result["job"]["id"],
                    "publish_at": target.get("publish_at"),
                    "status": "queued",
                    "created_at": utcnow(),
                }
            )
            await self.db.generation_deadlines.update_one(
                {"slot_key": slot_key},
                {
                    "$set": {
                        "status": "queued",
                        "video_id": result["video"]["id"],
                        "job_id": result["job"]["id"],
                        "updated_at": utcnow(),
                    }
                },
                upsert=True,
            )
            return [{"slot_key": slot_key, "video_id": result["video"]["id"], "topic": topic["title"]}]
        except Exception as exc:
            await self.db.schedule_executions.insert_one(
                {
                    "slot_key": f"{slot_key}|failed|{utcnow().timestamp()}",
                    "day": day,
                    "status": "failed",
                    "error_message": str(exc),
                    "created_at": utcnow(),
                }
            )
            return []
