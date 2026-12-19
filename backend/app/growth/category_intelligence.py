from __future__ import annotations

from typing import Any

from app.utils.time import utcnow


async def recent_category_counts(db, *, limit: int = 12) -> dict[str, int]:
    videos = await db.videos.find({}, {"category": 1, "created_at": 1}).sort("created_at", -1).limit(limit).to_list(length=limit)
    counts: dict[str, int] = {}
    for video in videos:
        name = video.get("category") or "Unknown"
        counts[name] = counts.get(name, 0) + 1
    return counts


async def category_performance_map(db, *, min_sample: int = 1) -> dict[str, dict[str, Any]]:
    rows = await db.category_performance.find({}).to_list(length=500)
    result: dict[str, dict[str, Any]] = {}
    for row in rows:
        sample = int(row.get("sample_size") or 0)
        if sample < min_sample:
            continue
        result[row["category"]] = row
    return result


async def select_category(
    db,
    *,
    categories: list[dict],
    performance: dict[str, dict[str, Any]] | None = None,
) -> dict:
    if not categories:
        raise ValueError("No enabled categories")
    recent = await recent_category_counts(db)
    performance = performance or await category_performance_map(db)
    scored = []
    for category in categories:
        name = category["name"]
        unused = await db.topics.count_documents(
            {"category_id": category["_id"], "enabled": {"$ne": False}, "is_used": False}
        )
        recent_count = recent.get(name, 0)
        perf = performance.get(name) or {}
        sample = int(perf.get("sample_size") or 0)
        avg_views = float(perf.get("avg_views") or 0)
        # Gradually increase allocation for winners, but never hard-eliminate losers.
        perf_score = 0.0
        if sample >= 3:
            perf_score = min(30.0, avg_views / 20.0)
        elif sample > 0:
            perf_score = 5.0
        diversity = max(0.0, 20.0 - recent_count * 10.0)
        priority = float(category.get("priority") or 0) / 10.0
        total = unused * 2.0 + diversity + perf_score + priority
        scored.append((total, unused, diversity, perf_score, category))
    scored.sort(key=lambda row: row[0], reverse=True)
    chosen = scored[0][4]
    return {
        "category": chosen,
        "selection_score": scored[0][0],
        "reason": (
            f"unused={scored[0][1]}, diversity={scored[0][2]:.1f}, "
            f"performance={scored[0][3]:.1f}, recent={recent.get(chosen['name'], 0)}"
        ),
        "recent_distribution": recent,
    }


async def upsert_category_performance(db, category: str, metrics: dict[str, Any]) -> None:
    existing = await db.category_performance.find_one({"category": category})
    sample = int((existing or {}).get("sample_size") or 0)
    prev_views = float((existing or {}).get("avg_views") or 0)
    views = metrics.get("views")
    if views is None:
        return
    new_sample = sample + 1
    avg_views = ((prev_views * sample) + float(views)) / new_sample if new_sample else float(views)
    await db.category_performance.update_one(
        {"category": category},
        {
            "$set": {
                "category": category,
                "sample_size": new_sample,
                "avg_views": round(avg_views, 2),
                "avg_likes": _rolling_avg(existing, "avg_likes", metrics.get("likes"), new_sample, sample),
                "avg_engagement_rate": _rolling_avg(
                    existing, "avg_engagement_rate", metrics.get("engagement_rate"), new_sample, sample
                ),
                "updated_at": utcnow(),
            },
            "$setOnInsert": {"created_at": utcnow()},
        },
        upsert=True,
    )


def _rolling_avg(existing: dict | None, key: str, value, new_sample: int, old_sample: int):
    if value is None:
        return (existing or {}).get(key)
    prev = float((existing or {}).get(key) or 0)
    if new_sample <= 1:
        return float(value)
    return round(((prev * old_sample) + float(value)) / new_sample, 4)


async def ensure_subcategory(db, parent_name: str, subcategory: str, description: str = "") -> dict | None:
    existing = await db.categories.find_one({"name": subcategory})
    if existing:
        return existing
    parent = await db.categories.find_one({"name": parent_name})
    if not parent:
        return None
    doc = {
        "name": subcategory,
        "description": description or f"Auto-discovered under {parent_name}",
        "enabled": True,
        "priority": max(40, int(parent.get("priority") or 50) - 10),
        "parent_category": parent_name,
        "auto_created": True,
        "created_at": utcnow(),
    }
    result = await db.categories.insert_one(doc)
    doc["_id"] = result.inserted_id
    return doc
