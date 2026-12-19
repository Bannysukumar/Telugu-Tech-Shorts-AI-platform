import json
from pathlib import Path

from app.core.config import get_settings
from app.database.mongo import get_database
from app.repositories.categories import CategoryRepository
from app.repositories.settings import SettingsRepository
from app.repositories.topics import TopicRepository
from app.utils.text import topic_hash
from app.utils.time import utcnow


DEFAULT_SETTINGS = {
    "app_name": "Telugu Tech Shorts AI",
    "timezone": "Asia/Kolkata",
    "retention_days": 90,
    "ollama_base_url": None,
    "ollama_model": None,
    "ollama_timeout_seconds": None,
    "ollama_temperature": None,
    "script_language": "te",
    "tts_provider": None,
    "tts_voice": None,
    "tts_rate": None,
    "tts_volume": None,
    "video_width": None,
    "video_height": None,
    "video_fps": None,
    "video_bitrate": None,
    "video_frame_stride": None,
    "default_duration_seconds": None,
    "subtitles_enabled": True,
    "animation_template": "educational_cards",
    "scheduler_enabled": None,
    "daily_video_count": None,
    "publish_times": None,
    "generate_lead_minutes": 240,
    "retry_limit": None,
    "worker_concurrency": None,
    "youtube_default_privacy": None,
    "cleanup_enabled": False,
    "research_enabled": False,
    "research_source_url": "",
    "growth_autonomous_enabled": True,
    "growth_research_frequency_minutes": 360,
    "publish_safety_buffer_minutes": 30,
    "growth_quality_threshold": 70,
    "growth_backup_ready_target": 1,
    "growth_manual_approval_mode": False,
    "growth_auto_approve_topics": True,
    "growth_publishing_optimization": True,
}


def _config_path(filename: str) -> Path:
    settings = get_settings()
    candidates = [
        Path(settings.config_dir) / filename,
        Path("/config") / filename,
        Path(__file__).resolve().parents[3] / "config" / filename,
        Path(__file__).resolve().parents[2] / "config" / filename,
    ]
    for path in candidates:
        if path.exists():
            return path
    raise FileNotFoundError(f"Missing config file: {filename}")


async def seed_defaults() -> None:
    db = get_database()
    categories = CategoryRepository(db)
    topics = TopicRepository(db)
    settings_repo = SettingsRepository(db)
    runtime = get_settings()

    existing_categories = await categories.list_all()
    name_to_id = {item["name"]: item["_id"] for item in existing_categories}

    if not existing_categories:
        payload = json.loads(_config_path("categories.json").read_text(encoding="utf-8"))
        now = utcnow()
        for item in payload:
            doc = {
                "name": item["name"],
                "description": item.get("description", ""),
                "enabled": item.get("enabled", True),
                "priority": item.get("priority", 0),
                "created_at": now,
            }
            saved = await categories.insert(doc)
            name_to_id[saved["name"]] = saved["_id"]

    topic_count = await db.topics.count_documents({})
    if topic_count == 0:
        payload = json.loads(_config_path("topics.json").read_text(encoding="utf-8"))
        now = utcnow()
        for item in payload:
            category_id = name_to_id.get(item["category"])
            if not category_id:
                continue
            hashed = topic_hash(item["title"])
            if await topics.find_by_hash(hashed):
                continue
            await topics.insert(
                {
                    "title": item["title"],
                    "category_id": category_id,
                    "difficulty": item.get("difficulty", "beginner"),
                    "language": "te",
                    "topic_hash": hashed,
                    "enabled": True,
                    "is_used": False,
                    "last_used_at": None,
                    "usage_history": [],
                    "created_at": now,
                }
            )

    current = await settings_repo.get_all_map()
    defaults = {
        **DEFAULT_SETTINGS,
        "app_name": runtime.app_name,
        "timezone": runtime.app_timezone,
        "ollama_base_url": runtime.ollama_base_url,
        "ollama_model": runtime.ollama_model,
        "ollama_timeout_seconds": runtime.ollama_timeout_seconds,
        "ollama_temperature": runtime.ollama_temperature,
        "tts_provider": runtime.tts_provider,
        "tts_voice": runtime.tts_voice,
        "tts_rate": runtime.tts_rate,
        "tts_volume": runtime.tts_volume,
        "video_width": runtime.video_width,
        "video_height": runtime.video_height,
        "video_fps": runtime.video_fps,
        "video_bitrate": runtime.video_bitrate,
        "video_frame_stride": runtime.video_frame_stride,
        "default_duration_seconds": runtime.default_duration_seconds,
        "scheduler_enabled": runtime.scheduler_enabled,
        "daily_video_count": runtime.daily_video_count,
        "publish_times": runtime.publish_time_list,
        "generate_lead_minutes": runtime.generate_lead_minutes,
        "retry_limit": runtime.job_max_attempts,
        "worker_concurrency": runtime.worker_concurrency,
        "youtube_default_privacy": runtime.youtube_default_privacy,
    }
    for key, value in defaults.items():
        if key not in current:
            await settings_repo.upsert(key, value)

    # Force faster render defaults when an older slow profile is still stored.
    try:
        stored_fps = int(current.get("video_fps") or runtime.video_fps or 24)
    except (TypeError, ValueError):
        stored_fps = runtime.video_fps
    if stored_fps > 24:
        await settings_repo.upsert("video_fps", 24)
    if str(current.get("video_bitrate") or "").upper() in {"8M", "6M", ""}:
        await settings_repo.upsert("video_bitrate", runtime.video_bitrate or "5M")
    if "video_frame_stride" not in current or int(current.get("video_frame_stride") or 0) < 1:
        await settings_repo.upsert("video_frame_stride", runtime.video_frame_stride or 2)
    try:
        stored_timeout = int(current.get("ollama_timeout_seconds") or runtime.ollama_timeout_seconds or 90)
    except (TypeError, ValueError):
        stored_timeout = runtime.ollama_timeout_seconds
    if stored_timeout > 90:
        await settings_repo.upsert("ollama_timeout_seconds", 90)
    # Move generation lead to 4 hours before publish when still on the old 90-min default.
    try:
        stored_lead = int(current.get("generate_lead_minutes") or 240)
    except (TypeError, ValueError):
        stored_lead = 240
    if stored_lead <= 90:
        await settings_repo.upsert("generate_lead_minutes", 240)
    # Prefer morning 8am slot when still on the old 09:00 default list.
    stored_times = current.get("publish_times")
    if stored_times in (None, ["09:00", "14:00", "20:00"], "09:00,14:00,20:00"):
        await settings_repo.upsert("publish_times", ["08:00", "14:00", "20:00"])

    if await db.scheduler_state.count_documents({}) == 0:
        await db.scheduler_state.insert_one(
            {
                "enabled": runtime.scheduler_enabled,
                "paused": False,
                "updated_at": utcnow(),
            }
        )
