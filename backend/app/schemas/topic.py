from typing import List, Optional

from pydantic import BaseModel, Field


class TopicCreateRequest(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    category_id: str
    difficulty: str = "beginner"
    language: str = "te"
    enabled: bool = True


class TopicUpdateRequest(BaseModel):
    title: Optional[str] = Field(default=None, min_length=3, max_length=200)
    category_id: Optional[str] = None
    difficulty: Optional[str] = None
    language: Optional[str] = None
    enabled: Optional[bool] = None


class TopicImportRequest(BaseModel):
    topics: List[TopicCreateRequest]


class CategoryCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    description: str = ""
    enabled: bool = True
    priority: int = 0


class CategoryUpdateRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=80)
    description: Optional[str] = None
    enabled: Optional[bool] = None
    priority: Optional[int] = None
