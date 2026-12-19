import pytest


@pytest.mark.asyncio
async def test_generate_creates_job(auth_client):
    response = await auth_client.post(
        "/api/v1/videos/generate",
        json={
            "topic": "What is Docker?",
            "auto_select_topic": False,
            "category": "DevOps",
            "difficulty": "beginner",
            "duration_seconds": 45,
            "animation_template": "educational_cards",
            "action": "save",
        },
    )
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["job"]["id"]
    assert data["video"]["id"]
    jobs = await auth_client.get("/api/v1/jobs")
    assert jobs.status_code == 200
    assert jobs.json()["total"] >= 1


@pytest.mark.asyncio
async def test_schedule_requires_future_time(auth_client):
    created = await auth_client.post(
        "/api/v1/videos/generate",
        json={
            "auto_select_topic": True,
            "category": "Programming",
            "difficulty": "beginner",
            "duration_seconds": 30,
            "action": "save",
        },
    )
    video_id = created.json()["video"]["id"]
    response = await auth_client.post(
        f"/api/v1/videos/{video_id}/schedule",
        json={"scheduled_publish_at": "2020-01-01T00:00:00Z"},
    )
    assert response.status_code in {409, 422}
