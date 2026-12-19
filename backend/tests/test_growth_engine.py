from datetime import datetime, timezone

import pytest

from app.growth.category_intelligence import select_category
from app.growth.content_optimizer import enhance_script_metadata, script_quality_score
from app.growth.discovery import educational_topics_from_subject, generate_original_ideas, infer_category
from app.growth.learning import engagement_rate, rebuild_insights
from app.growth.publishing import next_deadlines, recommend_slots
from app.growth.quality_gate import evaluate_quality
from app.growth.scoring import rank_candidates, score_topic
from app.utils.text import topic_hash


def test_infer_category_and_educational_topics():
    assert infer_category("Docker containers explained") == "DevOps"
    ideas = educational_topics_from_subject("Docker", "DevOps", "GitHub", "repo evidence")
    assert len(ideas) == 3
    assert all(item["topic_hash"] for item in ideas)
    assert "Docker" in ideas[0]["title"]


def test_duplicate_detection_via_hash():
    a = topic_hash("What is an API?")
    b = topic_hash("what is an api?")
    c = topic_hash("What is Git?")
    assert a == b
    assert a != c


def test_topic_scoring_and_ranking():
    candidates = [
        {
            "title": "What is an API?",
            "category": "Web development",
            "difficulty": "beginner",
            "sources": [{"name": "GitHub Trending Search", "evidence": "repo"}],
            "discovery_method": "research",
            "topic_hash": "a",
        },
        {
            "title": "Advanced quantum compiler internals",
            "category": "Computer science",
            "difficulty": "advanced",
            "sources": [],
            "discovery_method": "evergreen_generation",
            "topic_hash": "b",
        },
    ]
    ranked = rank_candidates(candidates, recent_category_counts={"Web development": 0})
    assert ranked[0]["title"] == "What is an API?"
    assert 0 <= ranked[0]["score"] <= 100
    scored = score_topic(candidates[0], recent_category_counts={"Web development": 3})
    assert scored["components"]["diversity_penalty"] > 0


def test_evergreen_generation_skips_existing():
    existing = {topic_hash("What is API?")}
    ideas = generate_original_ideas(existing)
    assert ideas
    assert all(item["topic_hash"] not in existing or "API" not in item["title"] for item in ideas[:5])


def test_script_quality_and_hooks():
    script = {
        "hook": "API అంటే ఏమిటి?",
        "introduction": "అప్లికేషన్ ఒక సమాధానం అడుగుతుంది",
        "definition": "API అనేది రెండు సిస్టమ్స్ మధ్య bridge",
        "analogy": "రెస్టారెంట్ waiter లాగా",
        "explanation": "request పంపితే response వస్తుంది",
        "example": "weather app API call చేస్తుంది",
        "summary": "API communicationని సులభం చేస్తుంది",
        "cta": "follow for more Telugu tech",
        "title": "What is an API?",
    }
    enhanced = enhance_script_metadata(script, "API")
    assert len(enhanced["hook_alternatives"]) == 3
    assert len(enhanced["title_candidates"]) == 3
    quality = script_quality_score(enhanced, 45)
    assert quality["score"] >= 70
    assert quality["telugu_ratio"] >= 0.35


def test_quality_gate_blocks_bad_video():
    result = evaluate_quality(
        video={"topic": "API", "title": "API", "description": "short", "duration": 45},
        script={"narration": "hello world only english", "hook": "x"},
        validation={},
        duplicate_topic=True,
        threshold=70,
    )
    assert result["passed"] is False
    assert result["score"] < 70


def test_quality_gate_passes_complete_video(tmp_path):
    video_file = tmp_path / "out.mp4"
    video_file.write_bytes(b"0" * 20_000)
    sub = tmp_path / "out.srt"
    sub.write_text("1\n00:00:00,000 --> 00:00:01,000\nTest\n", encoding="utf-8")
    thumb = tmp_path / "thumb.jpg"
    thumb.write_bytes(b"1234")
    script = {
        "hook": "API అంటే ఏమిటి అని ఎప్పుడైనా అనుకున్నారా",
        "introduction": "మన ఫోన్ యాప్ సమాధానం కోసం ప్రశ్న అడుగుతుంది",
        "definition": "API అనేది రెండు సిస్టమ్స్ మధ్య bridge లాంటిది",
        "analogy": "రెస్టారెంట్ లో waiter ఆర్డర్ తీసుకున్నట్టు",
        "explanation": "యాప్ request పంపితే సర్వర్ response పంపుతుంది",
        "example": "వాతావరణ యాప్ API call చేసి temperature చూపిస్తుంది",
        "summary": "API వల్ల apps సులభంగా data తీసుకుంటాయి",
        "cta": "ఇలాంటి Telugu tech shorts కోసం follow చేయండి",
        "title": "What is an API?",
        "description": "Beginner Telugu explanation of APIs for developers learning fundamentals every day.",
    }
    from app.ai.script_generator import narration_from_script

    script["narration"] = narration_from_script(script)
    result = evaluate_quality(
        video={
            "topic": "What is an API?",
            "title": "What is an API?",
            "description": script["description"],
            "duration": 45,
            "video_path": str(video_file),
        },
        script=script,
        validation={"duration": 45.2, "width": 1080, "height": 1920},
        subtitle_path=sub,
        video_path=video_file,
        thumbnail_path=thumb,
        duplicate_topic=False,
        threshold=70,
    )
    assert result["passed"] is True


def test_recommend_slots_provisional():
    slots = recommend_slots(daily_count=3)
    assert len(slots) == 3
    assert all(item["provisional"] for item in slots)


@pytest.mark.asyncio
async def test_next_deadlines_and_category_select(app_client):
    from app.database.mongo import get_database

    db = get_database()
    deadlines = await next_deadlines(db, daily_count=3, safety_buffer_minutes=30, generate_lead_minutes=90)
    assert isinstance(deadlines, list)
    categories = await db.categories.find({"enabled": True}).to_list(length=20)
    selected = await select_category(db, categories=categories)
    assert selected["category"]["name"]


@pytest.mark.asyncio
async def test_learning_insights_and_growth_api(auth_client):
    from app.database.mongo import get_database

    db = get_database()
    await db.video_analytics.insert_one(
        {
            "youtube_video_id": "abc123",
            "topic": "What is an API?",
            "category": "Web development",
            "hook_style": "curiosity",
            "title": "What is an API?",
            "duration": 45,
            "publication_slot": "09:00",
            "views": 120,
            "likes": 10,
            "comments": 2,
            "engagement_rate": engagement_rate(120, 10, 2),
            "age_hours": 48,
            "collected_at": datetime.now(timezone.utc),
            "created_at": datetime.now(timezone.utc),
        }
    )
    await db.video_analytics.insert_one(
        {
            "youtube_video_id": "def456",
            "topic": "What is Git?",
            "category": "Git/GitHub",
            "hook_style": "problem",
            "title": "What is Git?",
            "duration": 45,
            "publication_slot": "14:00",
            "views": 80,
            "likes": 5,
            "comments": 1,
            "engagement_rate": engagement_rate(80, 5, 1),
            "age_hours": 72,
            "collected_at": datetime.now(timezone.utc),
            "created_at": datetime.now(timezone.utc),
        }
    )
    await db.video_analytics.insert_one(
        {
            "youtube_video_id": "ghi789",
            "topic": "What is an API?",
            "category": "Web development",
            "hook_style": "curiosity",
            "title": "API beginners",
            "duration": 60,
            "publication_slot": "09:00",
            "views": 200,
            "likes": 20,
            "comments": 4,
            "engagement_rate": engagement_rate(200, 20, 4),
            "age_hours": 96,
            "collected_at": datetime.now(timezone.utc),
            "created_at": datetime.now(timezone.utc),
        }
    )
    insights = await rebuild_insights(db, min_sample=2)
    assert insights["sample_size"] == 3
    assert insights["best_categories"]

    overview = await auth_client.get("/api/v1/growth/overview")
    assert overview.status_code == 200
    body = overview.json()
    assert "topics_discovered" in body

    controls = await auth_client.get("/api/v1/growth/controls")
    assert controls.status_code == 200
    updated = await auth_client.put("/api/v1/growth/controls", json={"daily_video_count": 3, "quality_threshold": 75})
    assert updated.status_code == 200
    assert updated.json()["quality_threshold"] == 75

    publishing = await auth_client.get("/api/v1/growth/publishing")
    assert publishing.status_code == 200
    assert "disclaimer" in publishing.json()


@pytest.mark.asyncio
async def test_discovery_persist_and_duplicate_skip(auth_client):
    from app.database.mongo import get_database
    from app.growth.cycle import AutonomousCycle
    from app.services.settings_service import SettingsService
    from app.services.topic_service import TopicService

    db = get_database()
    cycle = AutonomousCycle(db, SettingsService(), TopicService())
    first = await cycle.discover_and_ingest(min_score=0)
    assert first["created_discoveries"] >= 1
    second = await cycle.discover_and_ingest(min_score=0)
    assert second["skipped_duplicates"] >= first["created_discoveries"] or second["created_discoveries"] == 0

    topics = await auth_client.get("/api/v1/growth/topics")
    assert topics.status_code == 200
    assert topics.json()["total"] >= 1


@pytest.mark.asyncio
async def test_scheduler_recovery_uses_growth(auth_client):
    from app.scheduler.service import SchedulerService

    service = SchedulerService()
    state = await service.get_state()
    assert "autonomous_enabled" in state
    assert state["daily_video_count"] >= 1
