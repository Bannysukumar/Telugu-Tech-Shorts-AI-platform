import pytest

from app.database.mongo import get_database


@pytest.mark.asyncio
async def test_mongo_connection_and_indexes(app_client):
    db = get_database()
    ping = await db.command("ping")
    assert ping.get("ok") == 1
    indexes = await db.users.index_information()
    assert "uniq_users_email" in indexes
    topic_indexes = await db.topics.index_information()
    assert "uniq_topics_hash" in topic_indexes
    video_indexes = await db.videos.index_information()
    assert "videos_generation_status" in video_indexes
    job_indexes = await db.jobs.index_information()
    assert "jobs_status" in job_indexes
