from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class SettingsUpdateRequest(BaseModel):
    values: Dict[str, Any]


class SchedulerUpdateRequest(BaseModel):
    enabled: Optional[bool] = None
    daily_video_count: Optional[int] = Field(default=None, ge=1, le=12)
    publish_times: Optional[List[str]] = None
    generate_lead_minutes: Optional[int] = Field(default=None, ge=15, le=720)
    timezone: Optional[str] = None
