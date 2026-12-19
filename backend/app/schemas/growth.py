from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class GrowthControlsUpdate(BaseModel):
    autonomous_enabled: Optional[bool] = None
    scheduler_enabled: Optional[bool] = None
    daily_video_count: Optional[int] = Field(default=None, ge=1, le=12)
    research_frequency_minutes: Optional[int] = Field(default=None, ge=60, le=1440)
    publish_safety_buffer_minutes: Optional[int] = Field(default=None, ge=10, le=180)
    generate_lead_minutes: Optional[int] = Field(default=None, ge=15, le=720)
    quality_threshold: Optional[int] = Field(default=None, ge=40, le=95)
    backup_ready_target: Optional[int] = Field(default=None, ge=0, le=5)
    manual_approval_mode: Optional[bool] = None
    auto_approve_topics: Optional[bool] = None
    publishing_optimization_enabled: Optional[bool] = None
    enable_subtitles: Optional[bool] = None
    timezone: Optional[str] = None
    publish_times: Optional[List[str]] = None


class DiscoveryReviewRequest(BaseModel):
    approve: bool


class CategoryEnableRequest(BaseModel):
    enabled: bool
