from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "Telugu Tech Shorts AI"
    app_env: str = "development"
    app_role: str = "api"
    app_timezone: str = "Asia/Kolkata"
    log_level: str = "INFO"
    public_base_url: str = "http://127.0.0.1:8080"
    cors_origins: str = "http://127.0.0.1:8080,http://localhost:8080,http://localhost:5173"

    jwt_secret_key: str = Field(default="dev-only-change-me-access-secret-key-32b")
    jwt_refresh_secret_key: str = Field(default="dev-only-change-me-refresh-secret-key-32")
    encryption_key: str = Field(default="")
    csrf_secret: str = Field(default="dev-only-csrf-secret")
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    refresh_token_remember_days: int = 30
    login_rate_limit: int = 5
    login_lockout_minutes: int = 15
    cookie_secure: bool = False
    cookie_samesite: str = "lax"

    mongodb_uri: str = "mongodb://127.0.0.1:27017"
    mongo_database: str = "telugu_tech_shorts"

    storage_root: str = "./storage"
    config_dir: str = "./config"

    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "llama3.1"
    ollama_timeout_seconds: int = 90
    ollama_temperature: float = 0.4

    tts_provider: str = "edge"
    tts_voice: str = "te-IN-ShrutiNeural"
    tts_rate: str = "+0%"
    tts_volume: str = "+0%"

    video_width: int = 1080
    video_height: int = 1920
    video_fps: int = 24
    video_bitrate: str = "5M"
    video_frame_stride: int = 2
    default_duration_seconds: int = 45

    scheduler_enabled: bool = True
    daily_video_count: int = 3
    publish_times: str = "08:00,14:00,20:00"
    # Start rendering this many minutes before the YouTube publish slot (4 hours default).
    generate_lead_minutes: int = 240
    worker_concurrency: int = 1
    job_max_attempts: int = 5
    job_timeout_seconds: int = 2400

    youtube_client_id: str = ""
    youtube_client_secret: str = ""
    youtube_redirect_uri: str = "http://127.0.0.1:8080/api/v1/youtube/callback"
    youtube_default_privacy: str = "private"

    research_source_url: str = ""
    research_enabled: bool = False

    @field_validator("cookie_samesite")
    @classmethod
    def validate_samesite(cls, value: str) -> str:
        allowed = {"lax", "strict", "none"}
        lowered = value.lower()
        if lowered not in allowed:
            raise ValueError("COOKIE_SAMESITE must be lax, strict, or none")
        return lowered

    @property
    def cors_origin_list(self) -> List[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]

    @property
    def publish_time_list(self) -> List[str]:
        return [item.strip() for item in self.publish_times.split(",") if item.strip()]

    @property
    def storage_path(self) -> Path:
        return Path(self.storage_root).resolve()

    @property
    def is_production(self) -> bool:
        return self.app_env.lower() == "production"

    def ensure_runtime_secrets(self) -> None:
        if self.is_production:
            insecure = {
                "dev-only-change-me-access-secret-key-32b",
                "dev-only-change-me-refresh-secret-key-32",
                "CHANGE_ME_GENERATE_A_LONG_RANDOM_SECRET",
                "CHANGE_ME_GENERATE_A_DIFFERENT_LONG_RANDOM_SECRET",
            }
            if self.jwt_secret_key in insecure or len(self.jwt_secret_key) < 32:
                raise RuntimeError("JWT_SECRET_KEY must be a strong unique value in production")
            if self.jwt_refresh_secret_key in insecure or len(self.jwt_refresh_secret_key) < 32:
                raise RuntimeError("JWT_REFRESH_SECRET_KEY must be a strong unique value in production")
            if not self.encryption_key or self.encryption_key.startswith("CHANGE_ME"):
                raise RuntimeError("ENCRYPTION_KEY must be a Fernet key in production")


@lru_cache
def get_settings() -> Settings:
    return Settings()
