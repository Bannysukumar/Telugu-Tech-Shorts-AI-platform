from __future__ import annotations

from typing import Any

from app.growth.category_intelligence import category_performance_map, recent_category_counts, select_category
from app.growth.discovery import generate_original_ideas, research_topic_opportunities
from app.growth.learning import channel_topic_boosts_from_insights, collect_video_analytics
from app.growth.publishing import next_deadlines
from app.growth.scoring import rank_candidates
from app.utils.text import topic_hash
from app.utils.time import utcnow


class AutonomousCycle:
    """Persistent RESEARCH → SELECT → GENERATE → SCHEDULE → LEARN loop helpers."""

    def __init__(self, db, settings_service, topic_service, youtube_client_factory=None):
        self.db = db
        self.settings = settings_service
        self.topics = topic_service
        self.youtube_client_factory = youtube_client_factory

    async def _setting(self, key: str, default):
        value = await self.settings.get_value(key, default)
        return default if value is None else value

    async def discover_and_ingest(self, *, min_score: float = 45.0, auto_approve: bool | None = None) -> dict[str, Any]:
        auto_approve = bool(await self._setting("growth_auto_approve_topics", True)) if auto_approve is None else auto_approve
        youtube = None
        if self.youtube_client_factory:
            try:
                youtube = self.youtube_client_factory()
            except Exception:
                youtube = None
        research = await research_topic_opportunities(youtube_client=youtube)
        candidates = research["candidates"]

        existing_hashes = set()
        for topic in await self.db.topics.find({}, {"topic_hash": 1}).to_list(length=20000):
            if topic.get("topic_hash"):
                existing_hashes.add(topic["topic_hash"])
        for discovery in await self.db.topic_discoveries.find({}, {"topic_hash": 1}).to_list(length=20000):
            if discovery.get("topic_hash"):
                existing_hashes.add(discovery["topic_hash"])

        if not candidates:
            candidates = generate_original_ideas(existing_hashes)

        latest_insight = await self.db.growth_insights.find_one({}, sort=[("generated_at", -1)])
        boosts = channel_topic_boosts_from_insights(latest_insight)
        performance = await category_performance_map(self.db)
        recent = await recent_category_counts(self.db)
        ranked = rank_candidates(
            candidates,
            category_performance=performance,
            channel_topic_boosts=boosts,
            recent_category_counts=recent,
        )

        created_discoveries = 0
        created_topics = 0
        skipped_duplicates = 0
        for item in ranked:
            hashed = item["topic_hash"]
            if hashed in existing_hashes:
                skipped_duplicates += 1
                continue
            if float(item.get("score") or 0) < min_score:
                continue
            status = "approved" if auto_approve else "pending_review"
            discovery_doc = {
                "title": item["title"],
                "category": item["category"],
                "difficulty": item.get("difficulty") or "beginner",
                "expected_audience": item.get("expected_audience"),
                "sources": item.get("sources") or [],
                "discovery_method": item.get("discovery_method"),
                "topic_hash": hashed,
                "normalized_title": item.get("normalized_title"),
                "score": item.get("score"),
                "score_components": item.get("components"),
                "reason": item.get("reason"),
                "provisional": item.get("provisional", False),
                "status": status,
                "discovered_at": utcnow(),
                "created_at": utcnow(),
            }
            await self.db.topic_discoveries.insert_one(discovery_doc)
            await self.db.topic_scores.insert_one(
                {
                    "topic_hash": hashed,
                    "title": item["title"],
                    "category": item["category"],
                    "score": item.get("score"),
                    "components": item.get("components"),
                    "reason": item.get("reason"),
                    "sources": item.get("sources") or [],
                    "created_at": utcnow(),
                }
            )
            created_discoveries += 1
            existing_hashes.add(hashed)

            if status == "approved":
                topic = await self._promote_discovery_to_topic(discovery_doc)
                if topic:
                    created_topics += 1

        await self.db.optimization_history.insert_one(
            {
                "kind": "topic_discovery",
                "summary": f"Discovered {created_discoveries}, promoted {created_topics}, skipped {skipped_duplicates}",
                "payload": {
                    "sources_used": research.get("sources_used"),
                    "unavailable_note": research.get("unavailable_note"),
                },
                "created_at": utcnow(),
            }
        )
        return {
            "created_discoveries": created_discoveries,
            "created_topics": created_topics,
            "skipped_duplicates": skipped_duplicates,
            "sources_used": research.get("sources_used") or [],
            "unavailable_note": research.get("unavailable_note"),
            "candidates_scored": len(ranked),
        }

    async def _promote_discovery_to_topic(self, discovery: dict) -> dict | None:
        from app.repositories.categories import CategoryRepository

        categories = CategoryRepository(self.db)
        category = await categories.find_by_name(discovery["category"])
        if not category:
            # Create category if a meaningful new area appears
            category = {
                "name": discovery["category"],
                "description": "Auto-created from topic discovery",
                "enabled": True,
                "priority": 60,
                "auto_created": True,
                "created_at": utcnow(),
            }
            result = await self.db.categories.insert_one(category)
            category["_id"] = result.inserted_id
        hashed = discovery["topic_hash"]
        existing = await self.db.topics.find_one({"topic_hash": hashed})
        if existing:
            return existing
        doc = {
            "title": discovery["title"],
            "category_id": category["_id"],
            "difficulty": discovery.get("difficulty") or "beginner",
            "language": "te",
            "topic_hash": hashed,
            "enabled": True,
            "is_used": False,
            "last_used_at": None,
            "usage_history": [],
            "discovery_score": discovery.get("score"),
            "discovery_reason": discovery.get("reason"),
            "discovery_sources": discovery.get("sources") or [],
            "created_at": utcnow(),
        }
        result = await self.db.topics.insert_one(doc)
        doc["_id"] = result.inserted_id
        await self.db.topic_discoveries.update_one(
            {"topic_hash": hashed},
            {"$set": {"status": "approved", "topic_id": result.inserted_id, "promoted_at": utcnow()}},
        )
        return doc

    async def ensure_topics_available(self) -> dict[str, Any]:
        unused = await self.db.topics.count_documents({"enabled": {"$ne": False}, "is_used": False})
        if unused > 0:
            return {"unused": unused, "discovered": None}
        discovered = await self.discover_and_ingest()
        unused = await self.db.topics.count_documents({"enabled": {"$ne": False}, "is_used": False})
        if unused == 0:
            # Last resort: recycle after discovery still empty
            await self.topics.ensure_topic_pool()
            unused = await self.db.topics.count_documents({"enabled": {"$ne": False}, "is_used": False})
        return {"unused": unused, "discovered": discovered}

    async def select_best_opportunity(self) -> dict[str, Any]:
        await self.ensure_topics_available()
        categories = await self.db.categories.find({"enabled": {"$ne": False}}).to_list(length=100)
        selection = await select_category(self.db, categories=categories)
        category = selection["category"]
        unused = await self.db.topics.find(
            {"category_id": category["_id"], "enabled": {"$ne": False}, "is_used": False}
        ).to_list(length=500)
        if not unused:
            unused = await self.db.topics.find({"enabled": {"$ne": False}, "is_used": False}).to_list(length=500)
        if not unused:
            raise RuntimeError("No topics available after discovery")

        latest_insight = await self.db.growth_insights.find_one({}, sort=[("generated_at", -1)])
        boosts = channel_topic_boosts_from_insights(latest_insight)
        performance = await category_performance_map(self.db)
        recent = await recent_category_counts(self.db)
        cat_ids = {t["category_id"] for t in unused}
        cat_map = {}
        async for cat in self.db.categories.find({"_id": {"$in": list(cat_ids)}}):
            cat_map[cat["_id"]] = cat["name"]
        candidates = []
        for topic in unused:
            candidates.append(
                {
                    "title": topic["title"],
                    "category": cat_map.get(topic["category_id"], category["name"]),
                    "difficulty": topic.get("difficulty") or "beginner",
                    "sources": topic.get("discovery_sources")
                    or [{"name": "topic_library", "evidence": "Existing library topic"}],
                    "discovery_method": "library" if not topic.get("discovery_score") else "discovered_library",
                    "topic_hash": topic.get("topic_hash") or topic_hash(topic["title"]),
                    "_topic": topic,
                }
            )

        ranked = rank_candidates(
            candidates,
            category_performance=performance,
            channel_topic_boosts=boosts,
            recent_category_counts=recent,
        )
        best = ranked[0]
        topic = best.pop("_topic")
        topic["category_name"] = best["category"]
        topic["selection_score"] = best.get("score")
        topic["selection_reason"] = best.get("reason")
        topic["category_selection_reason"] = selection["reason"]
        await self.db.optimization_history.insert_one(
            {
                "kind": "topic_selection",
                "summary": f"Selected '{topic['title']}' ({topic['category_name']}) score={best.get('score')}",
                "payload": {
                    "topic": topic["title"],
                    "category": topic["category_name"],
                    "score": best.get("score"),
                    "reason": best.get("reason"),
                    "category_reason": selection["reason"],
                },
                "created_at": utcnow(),
            }
        )
        return topic

    async def plan_deadlines(self) -> list[dict[str, Any]]:
        publish_times = await self._setting("publish_times", ["08:00", "14:00", "20:00"])
        if isinstance(publish_times, str):
            publish_times = [part.strip() for part in publish_times.split(",") if part.strip()]
        deadlines = await next_deadlines(
            self.db,
            timezone_name=str(await self._setting("timezone", "Asia/Kolkata")),
            publish_times=publish_times,
            daily_count=int(await self._setting("daily_video_count", 3) or 3),
            safety_buffer_minutes=int(await self._setting("publish_safety_buffer_minutes", 30) or 30),
            generate_lead_minutes=int(await self._setting("generate_lead_minutes", 240) or 240),
        )
        for item in deadlines:
            await self.db.generation_deadlines.update_one(
                {"slot_key": item["slot_key"]},
                {
                    "$set": {**item, "updated_at": utcnow()},
                    "$setOnInsert": {"status": "planned", "created_at": utcnow()},
                },
                upsert=True,
            )
        return deadlines

    async def learn(self) -> dict[str, Any]:
        if not self.youtube_client_factory:
            return {"collected": 0, "note": "YouTube client unavailable"}
        try:
            client = self.youtube_client_factory()
            return await collect_video_analytics(self.db, client)
        except Exception as exc:
            return {"collected": 0, "error": str(exc)}
