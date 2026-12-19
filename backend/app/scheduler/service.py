from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from app.database.mongo import get_database
from app.repositories.categories import CategoryRepository
from app.schemas.video import GenerateVideoRequest
from app.services.settings_service import SettingsService
from app.services.topic_service import TopicService
from app.services.video_service import VideoService
from app.utils.time import parse_hhmm, utcnow


class SchedulerService:
    def __init__(self):
        self.db = get_database()
        self.settings = SettingsService()
        self.topics = TopicService()
        self.videos = VideoService()
        self.categories = CategoryRepository()

    async def get_state(self) -> dict:
        state = await self.db.scheduler_state.find_one({}) or {"enabled": True, "paused": False}
        publish_times = await self.settings.get_value("publish_times", ["09:00", "14:00", "20:00"])
        return {
            "enabled": bool(await self.settings.get_value("scheduler_enabled", True)) and not state.get("paused", False),
            "paused": bool(state.get("paused", False)),
            "daily_video_count": int(await self.settings.get_value("daily_video_count", 3) or 3),
            "publish_times": publish_times,
            "generate_lead_minutes": int(await self.settings.get_value("generate_lead_minutes", 90) or 90),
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

    async def tick(self) -> list[dict]:
        state = await self.get_state()
        if not state["enabled"]:
            return []
        tz = ZoneInfo(state["timezone"] or "Asia/Kolkata")
        now_local = datetime.now(tz)
        created = []
        lead = timedelta(minutes=state["generate_lead_minutes"])
        for slot in state["publish_times"][: state["daily_video_count"]]:
            hour, minute = parse_hhmm(slot)
            publish_local = now_local.replace(hour=hour, minute=minute, second=0, microsecond=0)
            if publish_local < now_local:
                publish_local = publish_local + timedelta(days=1)
            generate_at = publish_local - lead
            slot_key = f"{publish_local.date().isoformat()}|{slot}"
            existing = await self.db.schedule_executions.find_one({"slot_key": slot_key})
            if existing:
                continue
            if now_local < generate_at:
                continue
            category = await self.topics.select_fair_category()
            request = GenerateVideoRequest(
                auto_select_topic=True,
                category=category["name"],
                difficulty="beginner",
                duration_seconds=int(await self.settings.get_value("default_duration_seconds", 45) or 45),
                animation_template=str(await self.settings.get_value("animation_template", "educational_cards")),
                enable_subtitles=True,
                generate_thumbnail=True,
                include_code_example=True,
                action="schedule",
                scheduled_publish_at=publish_local.astimezone(ZoneInfo("UTC")),
            )
            try:
                result = await self.videos.create_generation_job(request)
                await self.db.schedule_executions.insert_one(
                    {
                        "slot_key": slot_key,
                        "slot": slot,
                        "publish_at": publish_local.astimezone(ZoneInfo("UTC")),
                        "video_id": result["video"]["id"],
                        "job_id": result["job"]["id"],
                        "status": "queued",
                        "created_at": utcnow(),
                    }
                )
                created.append({"slot_key": slot_key, "video_id": result["video"]["id"]})
            except Exception as exc:
                await self.db.schedule_executions.insert_one(
                    {
                        "slot_key": slot_key,
                        "slot": slot,
                        "status": "failed",
                        "error_message": str(exc),
                        "created_at": utcnow(),
                    }
                )
        return created
