from __future__ import annotations

from datetime import timedelta
from typing import Any

from app.growth.category_intelligence import upsert_category_performance
from app.growth.publishing import ist_slot_from_datetime, record_slot_outcome
from app.utils.time import utcnow


def engagement_rate(views: int | None, likes: int | None, comments: int | None) -> float | None:
    if not views or views <= 0:
        return None
    likes = likes or 0
    comments = comments or 0
    return round(((likes + comments) / views) * 100, 4)


async def collect_video_analytics(db, youtube_client, *, limit: int = 40) -> dict[str, Any]:
    """Pull available YouTube statistics for published videos. Never invents metrics."""
    videos = (
        await db.videos.find({"publishing_status": "published", "youtube_video_id": {"$ne": None}})
        .sort("published_at", -1)
        .limit(limit)
        .to_list(length=limit)
    )
    collected = 0
    skipped = 0
    errors: list[str] = []
    for video in videos:
        yt_id = video.get("youtube_video_id")
        try:
            stats = await youtube_client.video_analytics(yt_id)
        except Exception as exc:
            errors.append(f"{yt_id}: {exc}")
            skipped += 1
            continue
        if not stats.get("available"):
            skipped += 1
            continue
        views = stats.get("views")
        likes = stats.get("likes")
        comments = stats.get("comments")
        rate = engagement_rate(views, likes, comments)
        age_hours = None
        if video.get("published_at"):
            age_hours = round((utcnow() - video["published_at"]).total_seconds() / 3600, 2)
        doc = {
            "video_id": video["_id"],
            "youtube_video_id": yt_id,
            "topic": video.get("topic"),
            "category": video.get("category"),
            "hook_style": ((video.get("script") or {}).get("selected_hook") or (video.get("script") or {}).get("hook") or "")[:120],
            "title": video.get("title"),
            "duration": video.get("duration"),
            "published_at": video.get("published_at"),
            "publication_slot": ist_slot_from_datetime(video.get("published_at") or video.get("scheduled_publish_at")),
            "views": views,
            "likes": likes,
            "comments": comments,
            "engagement_rate": rate,
            "average_view_duration": stats.get("average_view_duration"),
            "average_percentage_viewed": stats.get("average_percentage_viewed"),
            "viewed_vs_swiped": stats.get("viewed_vs_swiped"),
            "subscribers_gained": stats.get("subscribers_gained"),
            "age_hours": age_hours,
            "source": "youtube_data_api_statistics",
            "limitations": stats.get("watch_time_note"),
            "collected_at": utcnow(),
        }
        await db.video_analytics.update_one(
            {"youtube_video_id": yt_id},
            {"$set": doc, "$setOnInsert": {"created_at": utcnow()}},
            upsert=True,
        )
        await db.videos.update_one(
            {"_id": video["_id"]},
            {
                "$set": {
                    "analytics": {
                        "views": views,
                        "likes": likes,
                        "comments": comments,
                        "engagement_rate": rate,
                        "collected_at": utcnow(),
                        "available": True,
                    },
                    "updated_at": utcnow(),
                }
            },
        )
        if video.get("category"):
            await upsert_category_performance(
                db,
                video["category"],
                {"views": views, "likes": likes, "engagement_rate": rate},
            )
        slot = doc.get("publication_slot")
        if slot:
            await record_slot_outcome(db, slot, {"views": views})
        collected += 1
    insights = await rebuild_insights(db)
    return {"collected": collected, "skipped": skipped, "errors": errors[:10], "insights": insights}


async def rebuild_insights(db, *, min_sample: int = 3, window_days: int = 90) -> dict[str, Any]:
    since = utcnow() - timedelta(days=window_days)
    rows = await db.video_analytics.find({"collected_at": {"$gte": since}}).to_list(length=500)
    if not rows:
        insight = {
            "generated_at": utcnow(),
            "sample_size": 0,
            "note": "Insufficient analytics data. Insights are provisional until enough published videos have real metrics.",
            "best_topics": [],
            "best_categories": [],
            "best_hooks": [],
            "best_lengths": [],
            "best_titles": [],
            "best_slots": [],
            "weak_patterns": [],
            "recommendations": [
                "Publish consistently and collect real YouTube statistics before changing strategy aggressively.",
                "Keep category diversity while testing provisional IST slots.",
            ],
        }
        await db.growth_insights.insert_one(insight)
        return insight

    def top_by(key: str, metric: str = "views", limit: int = 5) -> list[dict[str, Any]]:
        buckets: dict[str, list[float]] = {}
        for row in rows:
            label = str(row.get(key) or "").strip()
            value = row.get(metric)
            if not label or value is None:
                continue
            # Fairness: prefer age-normalized rate when age known
            age = float(row.get("age_hours") or 0)
            normalized = float(value) / max(age / 24.0, 0.25) if age else float(value)
            buckets.setdefault(label, []).append(normalized)
        ranked = []
        for label, values in buckets.items():
            if len(values) < 1:
                continue
            ranked.append(
                {
                    "label": label[:160],
                    "sample_size": len(values),
                    "score": round(sum(values) / len(values), 2),
                    "provisional": len(values) < min_sample,
                }
            )
        ranked.sort(key=lambda item: (not item["provisional"], item["score"]), reverse=True)
        return ranked[:limit]

    best_topics = top_by("topic")
    best_categories = top_by("category")
    best_hooks = top_by("hook_style")
    best_titles = top_by("title")
    best_slots = top_by("publication_slot")
    length_buckets: dict[str, list[float]] = {}
    for row in rows:
        duration = int(row.get("duration") or 0)
        bucket = "45s" if duration <= 45 else ("60s" if duration <= 60 else "other")
        if row.get("views") is not None:
            length_buckets.setdefault(bucket, []).append(float(row["views"]))
    best_lengths = [
        {
            "label": label,
            "sample_size": len(values),
            "score": round(sum(values) / len(values), 2),
            "provisional": len(values) < min_sample,
        }
        for label, values in length_buckets.items()
    ]
    best_lengths.sort(key=lambda item: item["score"], reverse=True)

    weak = []
    for group in (best_topics, best_categories):
        for item in group:
            if item["sample_size"] >= min_sample and item["score"] < 5:
                weak.append(item)

    recommendations = []
    if best_categories and not best_categories[0]["provisional"]:
        recommendations.append(f"Gradually increase allocation for category '{best_categories[0]['label']}' based on rolling performance.")
    if best_slots and not best_slots[0]["provisional"]:
        recommendations.append(f"Test more publishes near {best_slots[0]['label']} IST while keeping other slots for comparison.")
    if best_hooks and not best_hooks[0]["provisional"]:
        recommendations.append("Reuse winning curiosity-hook patterns without copying exact wording.")
    recommendations.append("Avoid overfitting to a single viral outlier; require minimum sample thresholds.")
    if not recommendations:
        recommendations.append("Continue collecting comparable-age metrics before locking strategy.")

    insight = {
        "generated_at": utcnow(),
        "sample_size": len(rows),
        "window_days": window_days,
        "min_sample": min_sample,
        "best_topics": best_topics,
        "best_categories": best_categories,
        "best_hooks": best_hooks,
        "best_lengths": best_lengths,
        "best_titles": best_titles,
        "best_slots": best_slots,
        "weak_patterns": weak[:10],
        "recommendations": recommendations,
        "note": "Comparisons use age-normalized views when publish age is known. Low early views are not treated as automatic failure.",
    }
    await db.growth_insights.insert_one(insight)
    await db.optimization_history.insert_one(
        {
            "kind": "learning_update",
            "summary": f"Rebuilt insights from {len(rows)} analytics rows",
            "payload": {
                "best_categories": [item["label"] for item in best_categories[:3]],
                "best_slots": [item["label"] for item in best_slots[:3]],
            },
            "created_at": utcnow(),
        }
    )
    return insight


def channel_topic_boosts_from_insights(insights: dict[str, Any] | None) -> dict[str, float]:
    boosts: dict[str, float] = {}
    if not insights:
        return boosts
    for item in insights.get("best_topics") or []:
        if item.get("provisional"):
            continue
        label = str(item.get("label") or "")
        if label:
            boosts[label] = min(15.0, float(item.get("score") or 0) / 10.0)
    return boosts
