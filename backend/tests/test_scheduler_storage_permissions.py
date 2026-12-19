from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from app.scheduler.service import SchedulerService
from app.utils.files import asset_path, resolve_stored_path
from app.core.exceptions import AppError


@pytest.mark.asyncio
async def test_scheduler_pause_resume_and_duplicate_prevention(auth_client):
    paused = await auth_client.post("/api/v1/scheduler/pause")
    assert paused.status_code == 200
    assert paused.json()["paused"] is True
    resumed = await auth_client.post("/api/v1/scheduler/resume")
    assert resumed.status_code == 200
    service = SchedulerService()
    first = await service.tick()
    second = await service.tick()
    keys_first = {item["slot_key"] for item in first}
    keys_second = {item["slot_key"] for item in second}
    assert keys_first.isdisjoint(keys_second) or not keys_second


@pytest.mark.asyncio
async def test_settings_and_permissions(app_client, auth_client):
    from httpx import ASGITransport, AsyncClient
    from app.main import create_app

    transport = ASGITransport(app=create_app())
    async with AsyncClient(transport=transport, base_url="http://test") as anon:
        denied = await anon.get("/api/v1/settings")
    assert denied.status_code == 401
    ok = await auth_client.get("/api/v1/settings")
    assert ok.status_code == 200
    assert "youtube_client_secret" not in ok.json()
    updated = await auth_client.put("/api/v1/settings", json={"values": {"tts_voice": "te-IN-ShrutiNeural"}})
    assert updated.status_code == 200


def test_storage_path_safety(tmp_path, monkeypatch):
    monkeypatch.setenv("STORAGE_ROOT", str(tmp_path))
    from app.core.config import get_settings

    get_settings.cache_clear()
    path = asset_path("videos", "abc123", "mp4")
    assert path.parent.name == "videos"
    with pytest.raises(AppError):
        resolve_stored_path("../secrets.txt")
    get_settings.cache_clear()


@pytest.mark.asyncio
async def test_storage_cleanup(auth_client):
    response = await auth_client.post("/api/v1/settings/storage/cleanup")
    assert response.status_code == 200
    assert "retention_days" in response.json()
