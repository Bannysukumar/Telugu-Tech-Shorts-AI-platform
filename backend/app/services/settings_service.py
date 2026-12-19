from typing import Any

from app.core.config import get_settings
from app.core.exceptions import AppError
from app.repositories.settings import SettingsRepository
from app.utils.files import disk_usage

SECRET_KEYS = {
    "youtube_client_secret",
    "encryption_key",
    "jwt_secret_key",
    "mongodb_uri",
    "oauth_credentials",
}

PUBLIC_KEYS = {
    "app_name",
    "timezone",
    "retention_days",
    "ollama_base_url",
    "ollama_model",
    "ollama_timeout_seconds",
    "ollama_temperature",
    "script_language",
    "tts_provider",
    "tts_voice",
    "tts_rate",
    "tts_volume",
    "video_width",
    "video_height",
    "video_fps",
    "video_bitrate",
    "video_frame_stride",
    "default_duration_seconds",
    "subtitles_enabled",
    "animation_template",
    "scheduler_enabled",
    "daily_video_count",
    "publish_times",
    "generate_lead_minutes",
    "retry_limit",
    "worker_concurrency",
    "youtube_default_privacy",
    "cleanup_enabled",
    "research_enabled",
    "research_source_url",
}


class SettingsService:
    def __init__(self):
        self.repo = SettingsRepository()

    async def get_public_settings(self) -> dict[str, Any]:
        stored = await self.repo.get_all_map()
        runtime = get_settings()
        data = {key: stored.get(key) for key in PUBLIC_KEYS}
        data["storage"] = disk_usage()
        data["youtube_client_configured"] = bool(runtime.youtube_client_id and runtime.youtube_client_secret)
        data["youtube_redirect_uri"] = runtime.youtube_redirect_uri
        data["edge_tts_requires_internet"] = True
        data["edge_tts_availability_guaranteed"] = False
        return data

    async def update_settings(self, values: dict[str, Any]) -> dict[str, Any]:
        for key, value in values.items():
            if key in SECRET_KEYS:
                raise AppError("Secret settings cannot be updated through this endpoint", status_code=400)
            if key not in PUBLIC_KEYS:
                raise AppError(f"Unknown setting '{key}'", status_code=422)
            await self.repo.upsert(key, value)
        return await self.get_public_settings()

    async def get_value(self, key: str, default: Any = None) -> Any:
        stored = await self.repo.get_all_map()
        if key in stored and stored[key] is not None:
            return stored[key]
        return default
