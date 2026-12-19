from datetime import datetime, timedelta, timezone
from typing import Optional

from app.database.mongo import get_database
from app.utils.time import utcnow


class AnalyticsService:
    def __init__(self):
        self.db = get_database()

    async def dashboard_stats(self) -> dict:
        now = utcnow()
        start_today = datetime(now.year, now.month, now.day, tzinfo=timezone.utc)
        videos = self.db.videos
        return {
            "total_generated": await videos.count_documents({"generation_status": "completed"}),
            "total_published": await videos.count_documents({"publishing_status": "published"}),
            "scheduled": await videos.count_documents({"publishing_status": "scheduled"}),
            "processing": await videos.count_documents({"generation_status": {"$in": ["pending", "processing"]}}),
            "failed": await videos.count_documents({"$or": [{"generation_status": "failed"}, {"publishing_status": "failed"}]}),
            "generated_today": await videos.count_documents({"generation_status": "completed", "updated_at": {"$gte": start_today}}),
            "published_today": await videos.count_documents({"publishing_status": "published", "published_at": {"$gte": start_today}}),
            "total_topics": await self.db.topics.count_documents({}),
            "active_categories": await self.db.categories.count_documents({"enabled": True}),
        }

    async def charts(self, days: int = 14) -> dict:
        now = utcnow()
        start = now - timedelta(days=days - 1)
        pipeline_generated = [
            {"$match": {"created_at": {"$gte": start}}},
            {"$group": {"_id": {"$dateToString": {"format": "%Y-%m-%d", "date": "$created_at"}}, "count": {"$sum": 1}}},
            {"$sort": {"_id": 1}},
        ]
        generated_cursor = await self.db.videos.aggregate(pipeline_generated)
        generated = await generated_cursor.to_list(length=days + 5)
        published_cursor = await self.db.videos.aggregate(
            [
                {"$match": {"published_at": {"$gte": start}}},
                {"$group": {"_id": {"$dateToString": {"format": "%Y-%m-%d", "date": "$published_at"}}, "count": {"$sum": 1}}},
                {"$sort": {"_id": 1}},
            ]
        )
        published = await published_cursor.to_list(length=days + 5)
        failed_cursor = await self.db.videos.aggregate(
            [
                {"$match": {"generation_status": "failed", "updated_at": {"$gte": start}}},
                {"$group": {"_id": {"$dateToString": {"format": "%Y-%m-%d", "date": "$updated_at"}}, "count": {"$sum": 1}}},
                {"$sort": {"_id": 1}},
            ]
        )
        failed = await failed_cursor.to_list(length=days + 5)
        categories_cursor = await self.db.videos.aggregate(
            [
                {"$group": {"_id": "$category", "count": {"$sum": 1}}},
                {"$sort": {"count": -1}},
            ]
        )
        categories = await categories_cursor.to_list(length=50)
        total = await self.db.videos.count_documents({})
        completed = await self.db.videos.count_documents({"generation_status": "completed"})
        failed_count = await self.db.videos.count_documents({"generation_status": "failed"})
        published_count = await self.db.videos.count_documents({"publishing_status": "published"})
        publish_failed = await self.db.videos.count_documents({"publishing_status": "failed"})
        attempted_publish = published_count + publish_failed
        return {
            "generated_per_day": [{"date": row["_id"], "count": row["count"]} for row in generated],
            "published_per_day": [{"date": row["_id"], "count": row["count"]} for row in published],
            "failed_per_day": [{"date": row["_id"], "count": row["count"]} for row in failed],
            "category_distribution": [{"category": row["_id"] or "Unknown", "count": row["count"]} for row in categories],
            "generation_success_rate": round((completed / total) * 100, 2) if total else 0,
            "publishing_success_rate": round((published_count / attempted_publish) * 100, 2) if attempted_publish else 0,
        }

    async def overview(self, start: Optional[datetime] = None, end: Optional[datetime] = None) -> dict:
        query = {}
        if start or end:
            query["created_at"] = {}
            if start:
                query["created_at"]["$gte"] = start
            if end:
                query["created_at"]["$lte"] = end
        videos = await self.db.videos.find(query).to_list(length=5000)
        durations = [v.get("render_seconds") for v in videos if v.get("render_seconds")]
        monthly = {}
        for video in videos:
            created = video.get("created_at")
            if not created:
                continue
            key = created.strftime("%Y-%m")
            monthly.setdefault(key, {"generated": 0, "published": 0, "failed": 0})
            if video.get("generation_status") == "completed":
                monthly[key]["generated"] += 1
            if video.get("publishing_status") == "published":
                monthly[key]["published"] += 1
            if video.get("generation_status") == "failed":
                monthly[key]["failed"] += 1
        charts = await self.charts(30)
        return {
            **charts,
            "average_generation_seconds": round(sum(durations) / len(durations), 2) if durations else 0,
            "monthly": [{"month": key, **value} for key, value in sorted(monthly.items())],
            "youtube_views_available": False,
            "youtube_views_note": "YouTube view counts are shown only when the API returns them. This overview does not invent view metrics.",
        }

    async def channel_performance(self, *, limit: int = 20, refresh: bool = False) -> dict:
        """Last published Shorts with real YouTube views/likes + channel subscribers."""
        account = await self.db.youtube_accounts.find_one({"connected": True}) or await self.db.youtube_accounts.find_one({})
        channel_stats = (account or {}).get("channel_statistics") or {}
        channel = {
            "connected": bool((account or {}).get("connected")),
            "channel_id": (account or {}).get("channel_id"),
            "channel_name": (account or {}).get("channel_name"),
            "subscribers": _as_int(channel_stats.get("subscriberCount")),
            "total_views": _as_int(channel_stats.get("viewCount")),
            "video_count": _as_int(channel_stats.get("videoCount")),
        }

        if refresh and channel["connected"]:
            try:
                from app.youtube.client import YouTubeServiceClient

                client = YouTubeServiceClient()
                # Refresh channel subscriber snapshot.
                status = await client.status()
                if status.get("connected"):
                    # Pull fresh channel statistics via channels.list through a small helper path:
                    credentials = await client._credentials()
                    from googleapiclient.discovery import build

                    youtube = build("youtube", "v3", credentials=credentials, cache_discovery=False)
                    response = youtube.channels().list(part="snippet,statistics", mine=True).execute()
                    items = response.get("items") or []
                    if items:
                        stats = items[0].get("statistics") or {}
                        channel_stats = stats
                        channel.update(
                            {
                                "subscribers": _as_int(stats.get("subscriberCount")),
                                "total_views": _as_int(stats.get("viewCount")),
                                "video_count": _as_int(stats.get("videoCount")),
                                "channel_name": items[0].get("snippet", {}).get("title") or channel["channel_name"],
                            }
                        )
                        if account and account.get("_id"):
                            await self.db.youtube_accounts.update_one(
                                {"_id": account["_id"]},
                                {"$set": {"channel_statistics": stats, "updated_at": utcnow()}},
                            )
                # Refresh per-video analytics for recent published Shorts.
                from app.growth.learning import collect_video_analytics

                await collect_video_analytics(self.db, client, limit=limit)
            except Exception as exc:  # noqa: BLE001
                channel["refresh_error"] = str(exc)

        videos = (
            await self.db.videos.find({"publishing_status": "published", "youtube_video_id": {"$ne": None}})
            .sort("published_at", -1)
            .to_list(length=limit)
        )
        items = []
        for video in videos:
            analytics = (video.get("analytics") or {}) if isinstance(video.get("analytics"), dict) else {}
            # Prefer embedded analytics; fall back to latest video_analytics row.
            if analytics.get("views") is None:
                row = await self.db.video_analytics.find_one({"video_id": video["_id"]}, sort=[("collected_at", -1)])
                if row:
                    analytics = {
                        "views": row.get("views"),
                        "likes": row.get("likes"),
                        "comments": row.get("comments"),
                        "engagement_rate": row.get("engagement_rate"),
                        "collected_at": row.get("collected_at"),
                    }
            items.append(
                {
                    "id": str(video["_id"]),
                    "title": video.get("title") or video.get("topic"),
                    "category": video.get("category"),
                    "published_at": video.get("published_at").isoformat() if video.get("published_at") else None,
                    "youtube_video_id": video.get("youtube_video_id"),
                    "youtube_url": video.get("youtube_url")
                    or (f"https://www.youtube.com/watch?v={video['youtube_video_id']}" if video.get("youtube_video_id") else None),
                    "thumbnail_url": f"/api/v1/videos/{video['_id']}/thumbnail" if video.get("thumbnail_path") else None,
                    "views": _as_int(analytics.get("views")),
                    "likes": _as_int(analytics.get("likes")),
                    "comments": _as_int(analytics.get("comments")),
                    "engagement_rate": analytics.get("engagement_rate"),
                    "collected_at": analytics.get("collected_at").isoformat()
                    if getattr(analytics.get("collected_at"), "isoformat", None)
                    else analytics.get("collected_at"),
                }
            )

        return {
            "channel": channel,
            "videos": items,
            "note": "Views and likes come from YouTube only when the channel is connected. Numbers are never invented.",
            "refreshed": bool(refresh),
        }


def _as_int(value) -> int | None:
    if value is None or value == "":
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None
