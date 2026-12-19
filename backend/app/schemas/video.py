from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class GenerateVideoRequest(BaseModel):
    topic: Optional[str] = Field(default=None, max_length=200)
    auto_select_topic: bool = False
    category: str = Field(min_length=2, max_length=80)
    difficulty: str = Field(default="beginner")
    duration_seconds: int = Field(default=45)
    voice: Optional[str] = None
    animation_template: str = "educational_cards"
    enable_subtitles: bool = True
    generate_thumbnail: bool = True
    include_code_example: bool = True
    action: str = Field(default="save")  # save | schedule | publish
    scheduled_publish_at: Optional[datetime] = None


class VideoUpdateRequest(BaseModel):
    title: Optional[str] = Field(default=None, max_length=100)
    description: Optional[str] = Field(default=None, max_length=5000)
    hashtags: Optional[List[str]] = None


class ScheduleVideoRequest(BaseModel):
    scheduled_publish_at: datetime
    privacy: Optional[str] = None


class VideoListQuery(BaseModel):
    page: int = 1
    page_size: int = 20
    search: Optional[str] = None
    category: Optional[str] = None
    generation_status: Optional[str] = None
    publishing_status: Optional[str] = None
    sort_by: str = "created_at"
    sort_dir: str = "desc"
