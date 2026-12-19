from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from app.growth.constants import DEFAULT_PUBLISH_SLOTS
from app.utils.time import utcnow


def parse_hhmm(value: str) -> tuple[int, int]:
    hour, minute = value.strip().split(":")[:2]
    return int(hour), int(minute)


def slot_datetime(day: datetime, hhmm: str, tz: ZoneInfo) -> datetime:
    hour, minute = parse_hhmm(hhmm)
    return datetime(day.year, day.month, day.day, hour, minute, tzinfo=tz)


async def load_slot_performance(db) -> dict[str, dict[str, Any]]:
    rows = await db.publishing_slots.find({}).to_list(length=100)
    return {row["slot"]: row for row in rows}


def recommend_slots(
    *,
    candidate_slots: list[str] | None = None,
    performance: dict[str, dict[str, Any]] | None = None,
    daily_count: int = 3,
) -> list[dict[str, Any]]:
    slots = candidate_slots or DEFAULT_PUBLISH_SLOTS
    performance = performance or {}
    ranked = []
    for slot in slots:
        perf = performance.get(slot) or {}
        sample = int(perf.get("sample_size") or 0)
        avg_views = float(perf.get("avg_views") or 0)
        provisional = sample < 3
        confidence = "low" if provisional else ("medium" if sample < 10 else "high")
        score = avg_views if sample else 0.0
        # Prefer spreading across morning/afternoon/evening when data is thin.
        ranked.append(
            {
                "slot": slot,
                "score": score,
                "sample_size": sample,
                "confidence": confidence,
                "provisional": provisional,
                "note": (
                    "Provisional default IST test slot — insufficient channel data."
                    if provisional
                    else "Ranked from comparable historical channel performance."
                ),
            }
        )
    # Stable order for provisional: keep configured order. With data, sort by score.
    if any(not item["provisional"] for item in ranked):
        ranked.sort(key=lambda item: (not item["provisional"], item["score"]), reverse=True)
    selected = ranked[: max(1, daily_count)]
    return selected


async def next_deadlines(
    db,
    *,
    timezone_name: str = "Asia/Kolkata",
    publish_times: list[str] | None = None,
    daily_count: int = 3,
    safety_buffer_minutes: int = 30,
    generate_lead_minutes: int = 240,
) -> list[dict[str, Any]]:
    tz = ZoneInfo(timezone_name or "Asia/Kolkata")
    now_local = datetime.now(tz)
    performance = await load_slot_performance(db)
    recommended = recommend_slots(
        candidate_slots=publish_times or DEFAULT_PUBLISH_SLOTS,
        performance=performance,
        daily_count=daily_count,
    )
    deadlines = []
    for offset in range(0, 2):
        day = now_local + timedelta(days=offset)
        day_key = day.date().isoformat()
        for item in recommended:
            publish_at = slot_datetime(day, item["slot"], tz)
            if publish_at <= now_local:
                continue
            upload_by = publish_at - timedelta(minutes=safety_buffer_minutes)
            generate_by = publish_at - timedelta(minutes=generate_lead_minutes)
            slot_key = f"{day_key}|{item['slot']}"
            existing = await db.generation_deadlines.find_one({"slot_key": slot_key})
            if existing and existing.get("status") in {"queued", "running", "completed", "scheduled", "published"}:
                continue
            deadlines.append(
                {
                    "slot_key": slot_key,
                    "day": day_key,
                    "slot": item["slot"],
                    "publish_at": publish_at.astimezone(ZoneInfo("UTC")),
                    "upload_deadline": upload_by.astimezone(ZoneInfo("UTC")),
                    "generation_deadline": generate_by.astimezone(ZoneInfo("UTC")),
                    "safety_buffer_minutes": safety_buffer_minutes,
                    "confidence": item["confidence"],
                    "provisional": item["provisional"],
                    "note": item["note"],
                    "should_start_now": now_local >= generate_by.astimezone(tz) and now_local < publish_at,
                }
            )
    deadlines.sort(key=lambda row: row["publish_at"])
    return deadlines


async def next_available_publish_slot(
    db,
    *,
    timezone_name: str = "Asia/Kolkata",
    publish_times: list[str] | None = None,
    daily_count: int = 3,
    safety_buffer_minutes: int = 30,
    generate_lead_minutes: int = 240,
    exclude_video_id=None,
) -> dict[str, Any] | None:
    """Pick the soonest free IST publish slot for a finished Short."""
    deadlines = await next_deadlines(
        db,
        timezone_name=timezone_name,
        publish_times=publish_times,
        daily_count=daily_count,
        safety_buffer_minutes=safety_buffer_minutes,
        generate_lead_minutes=generate_lead_minutes,
    )
    for item in deadlines:
        publish_at = item["publish_at"]
        query: dict[str, Any] = {
            "publishing_status": {"$in": ["scheduled", "uploading", "published"]},
            "scheduled_publish_at": {
                "$gte": publish_at - timedelta(minutes=20),
                "$lte": publish_at + timedelta(minutes=20),
            },
        }
        if exclude_video_id is not None:
            query["_id"] = {"$ne": exclude_video_id}
        taken = await db.videos.find_one(query)
        if taken:
            continue
        return item
    return None


async def record_slot_outcome(db, slot: str, metrics: dict[str, Any]) -> None:
    if not slot or metrics.get("views") is None:
        return
    existing = await db.publishing_slots.find_one({"slot": slot})
    sample = int((existing or {}).get("sample_size") or 0)
    prev = float((existing or {}).get("avg_views") or 0)
    new_sample = sample + 1
    avg = ((prev * sample) + float(metrics["views"])) / new_sample
    await db.publishing_slots.update_one(
        {"slot": slot},
        {
            "$set": {
                "slot": slot,
                "sample_size": new_sample,
                "avg_views": round(avg, 2),
                "updated_at": utcnow(),
                "provisional": new_sample < 3,
            },
            "$setOnInsert": {"created_at": utcnow()},
        },
        upsert=True,
    )


def ist_slot_from_datetime(value: datetime | None, timezone_name: str = "Asia/Kolkata") -> str | None:
    if not value:
        return None
    tz = ZoneInfo(timezone_name)
    local = value.astimezone(tz) if value.tzinfo else value.replace(tzinfo=ZoneInfo("UTC")).astimezone(tz)
    return f"{local.hour:02d}:00"
