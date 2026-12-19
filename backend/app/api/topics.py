from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse

from app.api.deps import get_current_user
from app.schemas.topic import TopicCreateRequest, TopicImportRequest, TopicUpdateRequest
from app.services.topic_service import TopicService

router = APIRouter(prefix="/topics", tags=["topics"])


@router.get("")
async def list_topics(
    page: int = 1,
    page_size: int = 20,
    search: str | None = None,
    category_id: str | None = None,
    difficulty: str | None = None,
    enabled: bool | None = None,
    user=Depends(get_current_user),
):
    return await TopicService().list_topics(
        page=page,
        page_size=page_size,
        search=search,
        category_id=category_id,
        difficulty=difficulty,
        enabled=enabled,
    )


@router.post("")
async def create_topic(payload: TopicCreateRequest, user=Depends(get_current_user)):
    return await TopicService().create_topic(payload)


@router.put("/{topic_id}")
async def update_topic(topic_id: str, payload: TopicUpdateRequest, user=Depends(get_current_user)):
    return await TopicService().update_topic(topic_id, payload)


@router.delete("/{topic_id}")
async def delete_topic(topic_id: str, user=Depends(get_current_user)):
    await TopicService().delete_topic(topic_id)
    return {"message": "Topic deleted"}


@router.post("/import")
async def import_topics(payload: TopicImportRequest, user=Depends(get_current_user)):
    return await TopicService().import_topics(payload.topics)


@router.get("/export/json")
async def export_topics(user=Depends(get_current_user)):
    data = await TopicService().export_topics()
    return JSONResponse(data)
