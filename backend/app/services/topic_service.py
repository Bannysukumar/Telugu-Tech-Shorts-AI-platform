from typing import Any, Optional

from bson import ObjectId

from app.core.exceptions import AppError, ConflictError, NotFoundError
from app.repositories.categories import CategoryRepository
from app.repositories.topics import TopicRepository
from app.utils.ids import parse_object_id
from app.utils.serialization import serialize_document
from app.utils.text import topic_hash
from app.utils.time import utcnow


class TopicService:
    def __init__(self):
        self.topics = TopicRepository()
        self.categories = CategoryRepository()

    async def list_topics(
        self,
        *,
        page: int,
        page_size: int,
        search: Optional[str] = None,
        category_id: Optional[str] = None,
        difficulty: Optional[str] = None,
        enabled: Optional[bool] = None,
    ):
        query: dict[str, Any] = {}
        if search:
            query["title"] = {"$regex": search, "$options": "i"}
        if category_id:
            query["category_id"] = parse_object_id(category_id, "category_id")
        if difficulty:
            query["difficulty"] = difficulty
        if enabled is not None:
            query["enabled"] = enabled
        items, total = await self.topics.list_topics(query, (page - 1) * page_size, page_size)
        return {
            "items": [serialize_document(item) for item in items],
            "total": total,
            "page": page,
            "page_size": page_size,
            "pages": max(1, (total + page_size - 1) // page_size),
        }

    async def create_topic(self, payload) -> dict:
        category = await self.categories.find_by_id(parse_object_id(payload.category_id, "category_id"))
        if not category:
            raise NotFoundError("Category not found")
        hashed = topic_hash(payload.title)
        if await self.topics.find_by_hash(hashed):
            raise ConflictError("A topic with the same normalized title already exists")
        doc = {
            "title": payload.title.strip(),
            "category_id": category["_id"],
            "difficulty": payload.difficulty,
            "language": payload.language,
            "topic_hash": hashed,
            "enabled": payload.enabled,
            "is_used": False,
            "last_used_at": None,
            "usage_history": [],
            "created_at": utcnow(),
        }
        saved = await self.topics.insert(doc)
        return serialize_document(saved)

    async def update_topic(self, topic_id: str, payload) -> dict:
        oid = parse_object_id(topic_id)
        existing = await self.topics.find_by_id(oid)
        if not existing:
            raise NotFoundError("Topic not found")
        updates: dict[str, Any] = {}
        data = payload.model_dump(exclude_unset=True)
        if "title" in data and data["title"]:
            hashed = topic_hash(data["title"])
            other = await self.topics.find_by_hash(hashed)
            if other and other["_id"] != oid:
                raise ConflictError("A topic with the same normalized title already exists")
            updates["title"] = data["title"].strip()
            updates["topic_hash"] = hashed
        if "category_id" in data and data["category_id"]:
            category = await self.categories.find_by_id(parse_object_id(data["category_id"], "category_id"))
            if not category:
                raise NotFoundError("Category not found")
            updates["category_id"] = category["_id"]
        for field in ("difficulty", "language", "enabled"):
            if field in data and data[field] is not None:
                updates[field] = data[field]
        saved = await self.topics.update_by_id(oid, updates)
        return serialize_document(saved)

    async def delete_topic(self, topic_id: str) -> None:
        oid = parse_object_id(topic_id)
        deleted = await self.topics.delete_by_id(oid)
        if not deleted:
            raise NotFoundError("Topic not found")

    async def import_topics(self, topics: list) -> dict:
        created = 0
        skipped = 0
        for item in topics:
            try:
                await self.create_topic(item)
                created += 1
            except (ConflictError, NotFoundError, AppError):
                skipped += 1
        return {"created": created, "skipped": skipped}

    async def export_topics(self) -> list[dict]:
        items = await self.topics.collection.find({}).to_list(length=10000)
        exported = []
        for item in items:
            exported.append(
                {
                    "title": item["title"],
                    "category_id": str(item["category_id"]),
                    "difficulty": item.get("difficulty"),
                    "language": item.get("language", "te"),
                    "enabled": item.get("enabled", True),
                    "is_used": item.get("is_used", False),
                }
            )
        return exported

    async def select_topic(
        self,
        *,
        category_name: Optional[str] = None,
        difficulty: Optional[str] = None,
        allow_reuse: bool = False,
    ) -> dict:
        extra: dict[str, Any] = {}
        if difficulty:
            extra["difficulty"] = difficulty
        if category_name:
            category = await self.categories.find_by_name(category_name)
            if not category:
                raise NotFoundError("Category not found")
            extra["category_id"] = category["_id"]

        unused = await self.topics.unused_topics(extra)
        if not unused:
            if not allow_reuse:
                # Exhausted pool: recycle only after every enabled topic was used.
                enabled_query = {"enabled": {"$ne": False}}
                enabled_query.update(extra)
                remaining_enabled = await self.topics.collection.count_documents(enabled_query)
                if remaining_enabled == 0:
                    raise AppError("No enabled topics available", status_code=409, code="no_topics")
                await self.topics.reset_usage()
                unused = await self.topics.unused_topics(extra)
            else:
                unused = await self.topics.collection.find({"enabled": {"$ne": False}, **extra}).to_list(length=5000)
        if not unused:
            raise AppError("No topics available for selection", status_code=409, code="no_topics")

        unused.sort(key=lambda item: (item.get("last_used_at") is not None, item.get("last_used_at") or utcnow()))
        chosen = unused[0]
        return chosen

    async def mark_used(self, topic: dict, video_id) -> None:
        history = topic.get("usage_history") or []
        history.append({"video_id": str(video_id), "used_at": utcnow()})
        await self.topics.update_by_id(
            topic["_id"],
            {
                "is_used": True,
                "last_used_at": utcnow(),
                "usage_history": history[-50:],
            },
        )

    async def ensure_topic_pool(self) -> None:
        import json
        from pathlib import Path

        from app.core.config import get_settings

        settings = get_settings()
        candidates = [
            Path(settings.config_dir) / "topics.json",
            Path("/config/topics.json"),
            Path(__file__).resolve().parents[3] / "config" / "topics.json",
        ]
        path = next((item for item in candidates if item.exists()), None)
        if path:
            payload = json.loads(path.read_text(encoding="utf-8"))
            categories = {item["name"]: item for item in await self.categories.list_all()}
            for item in payload:
                category = categories.get(item["category"])
                if not category:
                    continue
                hashed = topic_hash(item["title"])
                if await self.topics.find_by_hash(hashed):
                    continue
                await self.topics.insert(
                    {
                        "title": item["title"],
                        "category_id": category["_id"],
                        "difficulty": item.get("difficulty", "beginner"),
                        "language": "te",
                        "topic_hash": hashed,
                        "enabled": True,
                        "is_used": False,
                        "last_used_at": None,
                        "usage_history": [],
                        "created_at": utcnow(),
                    }
                )
        unused = await self.topics.collection.count_documents({"enabled": {"$ne": False}, "is_used": False})
        if unused == 0:
            await self.topics.reset_usage()

    async def select_best_topic(self) -> dict:
        await self.ensure_topic_pool()
        category = await self.select_fair_category()
        unused = await self.topics.unused_topics({"category_id": category["_id"]})
        if not unused:
            unused = await self.topics.unused_topics({})
        if not unused:
            raise AppError("No topics available for selection", status_code=409, code="no_topics")

        def score(item: dict) -> tuple:
            title = str(item.get("title") or "")
            beginner = 1 if item.get("difficulty") == "beginner" else 0
            clear = 1 if title.lower().startswith("what is") or "explained" in title.lower() else 0
            return (beginner, clear, -len(title))

        unused.sort(key=score, reverse=True)
        chosen = unused[0]
        category_doc = await self.categories.find_by_id(chosen["category_id"])
        chosen["category_name"] = category_doc["name"] if category_doc else category["name"]
        return chosen

    async def select_fair_category(self) -> dict:
        categories = await self.categories.list_all(enabled_only=True)
        if not categories:
            raise AppError("No enabled categories", status_code=409, code="no_categories")
        scored = []
        for category in categories:
            unused_count = await self.topics.collection.count_documents(
                {"category_id": category["_id"], "enabled": {"$ne": False}, "is_used": False}
            )
            last_video = await self.topics.db.videos.find_one(
                {"category": category["name"]},
                sort=[("created_at", -1)],
            )
            scored.append((unused_count, category.get("priority", 0), last_video["created_at"] if last_video else None, category))
        scored.sort(key=lambda row: (-row[0], -row[1], row[2] or utcnow()))
        return scored[0][3]
