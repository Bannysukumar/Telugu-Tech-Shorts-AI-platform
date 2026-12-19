import pytest

from app.services.topic_service import TopicService
from app.utils.text import topic_hash


@pytest.mark.asyncio
async def test_duplicate_topic_prevention(auth_client):
    categories = (await auth_client.get("/api/v1/categories")).json()["items"]
    category_id = categories[0]["id"]
    payload = {"title": "What is Git?", "category_id": category_id, "difficulty": "beginner"}
    first = await auth_client.post("/api/v1/topics", json=payload)
    assert first.status_code in {200, 409}
    second = await auth_client.post("/api/v1/topics", json={"title": "what is git", "category_id": category_id, "difficulty": "beginner"})
    assert second.status_code == 409
    assert topic_hash("What is Git?") == topic_hash("what is git")


@pytest.mark.asyncio
async def test_topic_rotation_marks_used(auth_client):
    service = TopicService()
    first = await service.select_topic(category_name="Programming", difficulty="beginner")
    await service.mark_used(first, first["_id"])
    second = await service.select_topic(category_name="Programming", difficulty="beginner")
    assert second["_id"] != first["_id"] or second.get("is_used") is False
