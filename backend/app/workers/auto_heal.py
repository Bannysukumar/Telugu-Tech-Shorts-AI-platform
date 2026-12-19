"""Classify failures and apply safe auto-heal steps before a job retry."""

from __future__ import annotations

from typing import Any

from app.utils.files import delete_if_exists
from app.utils.time import utcnow


def classify_error(message: str) -> dict[str, Any]:
    text = (message or "").lower()
    if any(token in text for token in ("oauth", "token expired", "invalid_grant", "401")):
        return {"code": "youtube_oauth", "retryable": False, "heal": []}
    if "quota" in text:
        return {"code": "youtube_quota", "retryable": False, "heal": []}
    if "quality gate" in text:
        return {"code": "quality_gate", "retryable": True, "heal": ["clear_video", "clear_thumbnail"]}
    if any(token in text for token in ("render", "ffmpeg", "silent render", "visual validation")):
        return {"code": "render_failed", "retryable": True, "heal": ["clear_video", "clear_thumbnail", "clear_subtitles"]}
    if any(
        token in text
        for token in (
            "telugu",
            "script failed",
            "script generation",
            "malformed json",
            "invalid_ai_json",
            "expecting ',' delimiter",
            "delimiter",
            "json",
            "incomplete_script",
            "script_too_short",
            "script_not_telugu",
        )
    ):
        return {"code": "script_validation", "retryable": True, "heal": ["clear_script"]}
    if any(token in text for token in ("timeout", "timed out", "connection", "temporarily", "502", "503", "504")):
        return {"code": "transient", "retryable": True, "heal": []}
    if any(token in text for token in ("ollama", "model", "llm", "connection refused")):
        return {"code": "llm_unavailable", "retryable": True, "heal": []}
    return {"code": "unknown", "retryable": True, "heal": []}


async def apply_auto_heal(db, video_id, message: str, attempt: int, max_attempts: int) -> dict[str, Any]:
    classification = classify_error(message)
    video = await db.videos.find_one({"_id": video_id}) or {}
    heal_actions: list[str] = []

    if "clear_video" in classification["heal"] and video.get("video_path"):
        delete_if_exists(video.get("video_path"))
        heal_actions.append("cleared broken video file")
    if "clear_thumbnail" in classification["heal"] and video.get("thumbnail_path"):
        delete_if_exists(video.get("thumbnail_path"))
        heal_actions.append("cleared thumbnail")
    if "clear_subtitles" in classification["heal"] and video.get("subtitle_path"):
        delete_if_exists(video.get("subtitle_path"))
        heal_actions.append("cleared subtitles")
    if "clear_script" in classification["heal"]:
        heal_actions.append("will regenerate script")

    updates: dict[str, Any] = {
        "updated_at": utcnow(),
        "error_message": message,
        "auto_retry": {
            "status": "retrying" if classification["retryable"] else "blocked",
            "attempt": attempt,
            "max_attempts": max_attempts,
            "reason": message,
            "code": classification["code"],
            "heal_actions": heal_actions,
            "updated_at": utcnow(),
        },
    }
    if classification["retryable"]:
        updates["generation_status"] = "processing"
        updates["current_stage"] = "FAILED"
        updates["generation_progress"] = max(5, int(video.get("generation_progress") or 5))
        if "clear_script" in classification["heal"]:
            updates["script"] = None
        if "clear_video" in classification["heal"]:
            updates["video_path"] = None
            updates["validation"] = None
        if "clear_thumbnail" in classification["heal"]:
            updates["thumbnail_path"] = None
        if "clear_subtitles" in classification["heal"]:
            updates["subtitle_path"] = None
    else:
        updates["generation_status"] = "failed" if "upload" not in (message or "").lower() else video.get("generation_status", "completed")
        updates["auto_retry"]["status"] = "needs_manual_fix"

    await db.videos.update_one({"_id": video_id}, {"$set": updates})
    return {"classification": classification, "heal_actions": heal_actions}
