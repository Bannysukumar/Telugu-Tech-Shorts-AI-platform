from __future__ import annotations

from typing import Any, Optional

from app.database.mongo import get_database
from app.growth.cycle import AutonomousCycle
from app.growth.quality_gate import evaluate_quality
from app.services.settings_service import SettingsService
from app.services.topic_service import TopicService
from app.utils.serialization import serialize_document
from app.utils.time import utcnow


class GrowthService:
    def __init__(self):
        self.db = get_database()
        self.settings = SettingsService()
        self.topics = TopicService()

    def _cycle(self) -> AutonomousCycle:
        def youtube_factory():
            from app.youtube.client import YouTubeServiceClient

            return YouTubeServiceClient()

        return AutonomousCycle(self.db, self.settings, self.topics, youtube_client_factory=youtube_factory)

    async def overview(self) -> dict[str, Any]:
        discoveries = await self.db.topic_discoveries.count_documents({})
        selected = await self.db.optimization_history.count_documents({"kind": "topic_selection"})
        generated = await self.db.videos.count_documents({"generation_status": "completed"})
        published = await self.db.videos.count_documents({"publishing_status": "published"})
        latest_insight = await self.db.growth_insights.find_one({}, sort=[("generated_at", -1)])
        top_categories = (latest_insight or {}).get("best_categories") or []
        top_topics = (latest_insight or {}).get("best_topics") or []
        charts_cursor = await self.db.videos.aggregate(
            [
                {"$match": {"publishing_status": "published", "published_at": {"$ne": None}}},
                {"$group": {"_id": {"$dateToString": {"format": "%Y-%m-%d", "date": "$published_at"}}, "count": {"$sum": 1}}},
                {"$sort": {"_id": 1}},
                {"$limit": 30},
            ]
        )
        charts = await charts_cursor.to_list(length=30)
        growth_trend = [{"date": row["_id"], "published": row["count"]} for row in charts]
        controls = await self.get_controls()
        return {
            "topics_discovered": discoveries,
            "topics_selected": selected,
            "videos_generated": generated,
            "videos_published": published,
            "top_categories": top_categories[:5],
            "top_topics": top_topics[:5],
            "growth_trend": growth_trend,
            "autonomous_enabled": controls.get("autonomous_enabled"),
            "daily_video_target": controls.get("daily_video_count"),
            "latest_insight_note": (latest_insight or {}).get("note"),
        }

    async def list_discoveries(
        self, *, page: int = 1, page_size: int = 20, status: Optional[str] = None
    ) -> dict[str, Any]:
        query: dict[str, Any] = {}
        if status:
            query["status"] = status
        total = await self.db.topic_discoveries.count_documents(query)
        items = (
            await self.db.topic_discoveries.find(query)
            .sort("discovered_at", -1)
            .skip((page - 1) * page_size)
            .limit(page_size)
            .to_list(length=page_size)
        )
        return {
            "items": [serialize_document(item) for item in items],
            "total": total,
            "page": page,
            "page_size": page_size,
            "pages": max(1, (total + page_size - 1) // page_size),
        }

    async def review_discovery(self, discovery_id: str, approve: bool) -> dict[str, Any]:
        from bson import ObjectId

        from app.core.exceptions import NotFoundError

        oid = ObjectId(discovery_id)
        doc = await self.db.topic_discoveries.find_one({"_id": oid})
        if not doc:
            raise NotFoundError("Discovery not found")
        if approve:
            promoted = await self._cycle()._promote_discovery_to_topic(doc)
            await self.db.topic_discoveries.update_one(
                {"_id": oid}, {"$set": {"status": "approved", "reviewed_at": utcnow()}}
            )
            return {"status": "approved", "topic": serialize_document(promoted)}
        await self.db.topic_discoveries.update_one(
            {"_id": oid}, {"$set": {"status": "rejected", "reviewed_at": utcnow()}}
        )
        return {"status": "rejected"}

    async def run_discovery(self) -> dict[str, Any]:
        return await self._cycle().discover_and_ingest()

    async def category_intelligence(self) -> dict[str, Any]:
        categories = await self.db.categories.find({}).to_list(length=200)
        performance_rows = await self.db.category_performance.find({}).to_list(length=200)
        performance = {row["category"]: serialize_document(row) for row in performance_rows}
        recent = {}
        recent_videos = await self.db.videos.find({}, {"category": 1}).sort("created_at", -1).limit(30).to_list(length=30)
        for video in recent_videos:
            name = video.get("category") or "Unknown"
            recent[name] = recent.get(name, 0) + 1
        items = []
        for category in categories:
            name = category["name"]
            perf = performance.get(name) or {}
            items.append(
                {
                    "id": str(category["_id"]),
                    "name": name,
                    "enabled": category.get("enabled", True),
                    "priority": category.get("priority", 0),
                    "auto_created": bool(category.get("auto_created")),
                    "recent_publishes": recent.get(name, 0),
                    "performance": perf,
                    "recommendation": _category_recommendation(perf, recent.get(name, 0)),
                }
            )
        return {"items": items, "recent_distribution": recent}

    async def set_category_enabled(self, category_id: str, enabled: bool) -> dict[str, Any]:
        from bson import ObjectId

        from app.core.exceptions import NotFoundError

        result = await self.db.categories.update_one(
            {"_id": ObjectId(category_id)}, {"$set": {"enabled": enabled, "updated_at": utcnow()}}
        )
        if not result.matched_count:
            raise NotFoundError("Category not found")
        return {"id": category_id, "enabled": enabled}

    async def content_optimizer(self, limit: int = 20) -> dict[str, Any]:
        items = await self.db.content_experiments.find({}).sort("created_at", -1).limit(limit).to_list(length=limit)
        return {"items": [serialize_document(item) for item in items]}

    async def publishing_optimizer(self) -> dict[str, Any]:
        slots = await self.db.publishing_slots.find({}).to_list(length=50)
        deadlines = await self.db.generation_deadlines.find({}).sort("publish_at", 1).limit(20).to_list(length=20)
        experiments = await self.db.publishing_experiments.find({}).sort("created_at", -1).limit(20).to_list(length=20)
        planned = await self._cycle().plan_deadlines()
        return {
            "slots": [serialize_document(item) for item in slots],
            "deadlines": [serialize_document(item) for item in deadlines],
            "planned": [
                {
                    **item,
                    "publish_at": item["publish_at"].isoformat(),
                    "upload_deadline": item["upload_deadline"].isoformat(),
                    "generation_deadline": item["generation_deadline"].isoformat(),
                }
                for item in planned
            ],
            "experiments": [serialize_document(item) for item in experiments],
            "disclaimer": "No publishing time guarantees more views. Slots with low sample size are provisional.",
        }

    async def learning_center(self) -> dict[str, Any]:
        latest = await self.db.growth_insights.find_one({}, sort=[("generated_at", -1)])
        history = await self.db.optimization_history.find({"kind": "learning_update"}).sort("created_at", -1).limit(20).to_list(length=20)
        return {
            "latest": serialize_document(latest),
            "history": [serialize_document(item) for item in history],
        }

    async def run_learning(self) -> dict[str, Any]:
        return await self._cycle().learn()

    async def get_controls(self) -> dict[str, Any]:
        async def val(key, default):
            value = await self.settings.get_value(key, default)
            return default if value is None else value

        return {
            "autonomous_enabled": bool(await val("growth_autonomous_enabled", True)),
            "scheduler_enabled": bool(await val("scheduler_enabled", True)),
            "daily_video_count": int(await val("daily_video_count", 3) or 3),
            "research_frequency_minutes": int(await val("growth_research_frequency_minutes", 360) or 360),
            "publish_safety_buffer_minutes": int(await val("publish_safety_buffer_minutes", 30) or 30),
            "generate_lead_minutes": int(await val("generate_lead_minutes", 240) or 240),
            "quality_threshold": int(await val("growth_quality_threshold", 65) or 65),
            "backup_ready_target": int(await val("growth_backup_ready_target", 1) or 1),
            "manual_approval_mode": bool(await val("growth_manual_approval_mode", False)),
            "auto_approve_topics": bool(await val("growth_auto_approve_topics", True)),
            "publishing_optimization_enabled": bool(await val("growth_publishing_optimization", True)),
            "enable_subtitles": bool(await val("subtitles_enabled", True)),
            "timezone": await val("timezone", "Asia/Kolkata"),
            "publish_times": await val("publish_times", ["08:00", "14:00", "20:00"]),
        }

    async def update_controls(self, payload: dict[str, Any]) -> dict[str, Any]:
        mapping = {
            "autonomous_enabled": "growth_autonomous_enabled",
            "scheduler_enabled": "scheduler_enabled",
            "daily_video_count": "daily_video_count",
            "research_frequency_minutes": "growth_research_frequency_minutes",
            "publish_safety_buffer_minutes": "publish_safety_buffer_minutes",
            "generate_lead_minutes": "generate_lead_minutes",
            "quality_threshold": "growth_quality_threshold",
            "backup_ready_target": "growth_backup_ready_target",
            "manual_approval_mode": "growth_manual_approval_mode",
            "auto_approve_topics": "growth_auto_approve_topics",
            "publishing_optimization_enabled": "growth_publishing_optimization",
            "enable_subtitles": "subtitles_enabled",
            "timezone": "timezone",
            "publish_times": "publish_times",
        }
        for field, key in mapping.items():
            if field in payload and payload[field] is not None:
                await self.settings.repo.upsert(key, payload[field])
        return await self.get_controls()

    async def evaluate_video_quality(self, video: dict[str, Any]) -> dict[str, Any]:
        threshold = int(await self.settings.get_value("growth_quality_threshold", 70) or 70)
        duplicate = False
        topic = video.get("topic")
        if topic:
            from app.utils.text import topic_hash

            hashed = topic_hash(topic)
            other = await self.db.videos.find_one(
                {
                    "topic_hash": hashed,
                    "_id": {"$ne": video["_id"]},
                    "publishing_status": {"$in": ["published", "scheduled", "uploading"]},
                }
            )
            duplicate = other is not None
        from pathlib import Path

        from app.utils.files import resolve_stored_path

        def maybe_path(value):
            if not value:
                return None
            try:
                return resolve_stored_path(value)
            except Exception:
                return Path(value) if Path(str(value)).exists() else None

        result = evaluate_quality(
            video=video,
            script=video.get("script"),
            validation=video.get("validation"),
            subtitle_path=maybe_path(video.get("subtitle_path")),
            video_path=maybe_path(video.get("video_path")),
            thumbnail_path=maybe_path(video.get("thumbnail_path")),
            duplicate_topic=duplicate,
            threshold=threshold,
        )
        await self.db.videos.update_one(
            {"_id": video["_id"]},
            {"$set": {"quality_gate": result, "updated_at": utcnow()}},
        )
        return result


def _category_recommendation(perf: dict, recent: int) -> str:
    sample = int(perf.get("sample_size") or 0)
    avg = float(perf.get("avg_views") or 0)
    if sample < 3:
        return "Keep testing — insufficient sample to change allocation."
    if avg >= 50 and recent < 2:
        return "Gradually increase allocation."
    if avg < 10 and recent >= 2:
        return "Reduce allocation temporarily; do not eliminate."
    return "Maintain current rotation."
