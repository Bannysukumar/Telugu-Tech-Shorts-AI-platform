from __future__ import annotations

from pathlib import Path
from typing import Any

from app.ai.script_generator import telugu_ratio
from app.growth.content_optimizer import script_quality_score
from app.utils.text import topic_hash


PROHIBITED_PATTERNS = [
    "buy followers",
    "fake views",
    "guaranteed viral",
    "click here now to get rich",
]


def evaluate_quality(
    *,
    video: dict[str, Any],
    script: dict[str, Any] | None = None,
    validation: dict[str, Any] | None = None,
    subtitle_path: Path | None = None,
    video_path: Path | None = None,
    thumbnail_path: Path | None = None,
    duplicate_topic: bool = False,
    threshold: int = 70,
) -> dict[str, Any]:
    script = script or video.get("script") or {}
    validation = validation or video.get("validation") or {}
    checks: list[dict[str, Any]] = []
    score = 100

    def fail(name: str, penalty: int, detail: str):
        nonlocal score
        score -= penalty
        checks.append({"name": name, "passed": False, "detail": detail})

    def ok(name: str, detail: str = ""):
        checks.append({"name": name, "passed": True, "detail": detail})

    topic = str(video.get("topic") or "")
    if topic:
        ok("topic_present", topic)
    else:
        fail("topic_present", 20, "missing topic")

    script_score = script_quality_score(script, int(video.get("duration") or 45))
    # Weighted blend — do not let a soft script heuristic alone tank an otherwise good Short.
    score = int(round(score * 0.55 + (script_score["score"] + 10) * 0.45))
    checks.extend(script_score["checks"])

    narration = str(script.get("narration") or "")
    if telugu_ratio(narration) >= 0.35:
        ok("narration_telugu")
    else:
        fail("narration_telugu", 20, "insufficient Telugu")

    if validation.get("duration"):
        ok("playable_duration", str(validation.get("duration")))
    else:
        fail("playable_duration", 25, "missing validation duration")

    width = validation.get("width") or video.get("width")
    height = validation.get("height") or video.get("height")
    if width == 1080 and height == 1920:
        ok("vertical_resolution", f"{width}x{height}")
    else:
        fail("vertical_resolution", 20, f"{width}x{height}")

    if video_path and video_path.exists() and video_path.stat().st_size > 10_000:
        ok("video_file_present")
    elif video.get("video_path"):
        ok("video_path_recorded")
    else:
        fail("video_file_present", 25, "missing video file")

    if subtitle_path and subtitle_path.exists() and subtitle_path.stat().st_size > 20:
        ok("subtitles_present")
    elif video.get("subtitle_path"):
        ok("subtitles_path_recorded")
    else:
        # Soft penalty — missing burn-in should not block publish when file is optional.
        fail("subtitles_present", 4, "subtitle file missing")

    if thumbnail_path and thumbnail_path.exists():
        ok("thumbnail_present")
    elif video.get("thumbnail_path"):
        ok("thumbnail_path_recorded")
    else:
        fail("thumbnail_present", 4, "thumbnail missing")

    title = str(video.get("title") or script.get("title") or "")
    if 8 <= len(title) <= 100:
        ok("title_length")
    else:
        fail("title_length", 8, f"len={len(title)}")

    description = str(video.get("description") or script.get("description") or "")
    if len(description.strip()) >= 20:
        ok("description_complete")
    else:
        fail("description_complete", 8, "description too short")

    if duplicate_topic:
        fail("no_duplicate_topic", 30, "duplicate topic recently published")
    else:
        ok("no_duplicate_topic")

    lowered = f"{title} {description} {narration}".lower()
    if any(pattern in lowered for pattern in PROHIBITED_PATTERNS):
        fail("safe_content", 40, "prohibited promotional phrasing")
    else:
        ok("safe_content")

    # Copyright: only basic originality heuristics — never claim clearance.
    ok(
        "copyright_note",
        "Automated checks cannot guarantee copyright clearance. Original educational narration only.",
    )

    score = max(0, min(100, int(score)))
    critical = {
        "playable_duration",
        "vertical_resolution",
        "video_file_present",
        "narration_telugu",
        "no_duplicate_topic",
        "safe_content",
    }
    critical_failed = [c for c in checks if not c["passed"] and c["name"] in critical]
    passed = score >= threshold and not critical_failed
    return {
        "score": score,
        "passed": passed,
        "threshold": threshold,
        "checks": checks,
        "script_quality": script_score,
        "copyright_disclaimer": "Automated checks do not guarantee copyright clearance.",
        "topic_hash": topic_hash(topic) if topic else None,
    }
