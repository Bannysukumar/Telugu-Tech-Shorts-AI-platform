from __future__ import annotations

import re
from typing import Any

from app.ai.script_generator import REQUIRED_SECTIONS, estimate_word_budget, narration_from_script, telugu_ratio, validate_script
from app.utils.time import utcnow


HOOK_SYSTEM = """You are a Telugu Shorts retention specialist.
Return ONLY valid JSON with keys: hooks (array of 3 short Telugu curiosity hooks),
selected_hook_index (0-2), title_candidates (array of 3 strings), selected_title_index (0-2),
description (string), hashtags (array), keywords (array), thumbnail_headline (short Telugu/English),
thumbnail_instructions (string), hook_scores (array of numbers 0-100).
Rules: no misleading clickbait, no fake claims, educational curiosity only.
"""


RETENTION_STRUCTURE = """
Timing targets for a {duration}s Short (adapt proportionally):
0-2s: powerful curiosity hook
2-8s: introduce the problem/question
8-35s: explain simply in Telugu
35-48s: real-world example
48-55s: key takeaway
55-60s: natural CTA
One main concept. Short spoken sentences. Beginner Telugu. Keep technical terms in English when helpful.
"""


def build_retention_prompt(
    *,
    topic: str,
    category: str,
    difficulty: str,
    duration_seconds: int,
    include_code: bool,
    research: dict[str, Any],
    previous_explanations: list[str],
) -> str:
    avoid = "\n".join(previous_explanations or [])[:1500]
    return f"""
Create an original high-retention Telugu educational Shorts script.
Topic: {topic}
Category: {category}
Difficulty: {difficulty}
Target duration seconds: {duration_seconds}
Maximum narration words: {estimate_word_budget(duration_seconds)[1]}
Include code example: {include_code}
{RETENTION_STRUCTURE.format(duration=duration_seconds)}
Also include in JSON:
- hook_alternatives: exactly 3 different Telugu hooks
- selected_hook: the strongest hook (must match one alternative)
- title_candidates: exactly 3 title options
- selected_title: the strongest title
Research status: {research}
Previous explanations to avoid repeating:
{avoid or "None"}
"""


def enhance_script_metadata(script: dict[str, Any], topic: str) -> dict[str, Any]:
    """Ensure hook/title alternatives exist even if the model omitted them."""
    hook = str(script.get("hook") or "").strip()
    alternatives = script.get("hook_alternatives")
    if not isinstance(alternatives, list) or len(alternatives) < 3:
        alternatives = [
            hook or f"{topic} అంటే ఏమిటి?",
            f"ఈ ఒక్క విషయం తెలిస్తే {topic} clear అవుతుంది",
            f"Beginners {topic} ఎందుకు confuse అవుతారు?",
        ]
    script["hook_alternatives"] = [str(item).strip() for item in alternatives[:3]]
    if not hook:
        script["hook"] = script["hook_alternatives"][0]
        script["selected_hook"] = script["hook_alternatives"][0]
    else:
        script["selected_hook"] = script.get("selected_hook") or hook
        if script["selected_hook"] not in script["hook_alternatives"]:
            script["hook_alternatives"][0] = script["selected_hook"]
        script["hook"] = script["selected_hook"]

    title = str(script.get("title") or topic).strip()
    titles = script.get("title_candidates")
    if not isinstance(titles, list) or len(titles) < 3:
        titles = [
            title,
            f"{topic} explained in 60 seconds",
            f"What is {topic}? Beginner guide",
        ]
    script["title_candidates"] = [str(item).strip()[:100] for item in titles[:3]]
    script["selected_title"] = str(script.get("selected_title") or script["title_candidates"][0])[:100]
    script["title"] = script["selected_title"]

    if not script.get("thumbnail_headline"):
        script["thumbnail_headline"] = script.get("telugu_title") or script["title"]
    if not script.get("thumbnail_instructions"):
        script["thumbnail_instructions"] = (
            "Large readable headline, dark high-contrast background, one simple visual metaphor, "
            "no clutter, mobile-first typography."
        )
    if not isinstance(script.get("hashtags"), list) or not script["hashtags"]:
        script["hashtags"] = ["#TeluguTech", "#Shorts", "#Education"]
    # Strip unrelated spam hashtags
    script["hashtags"] = [tag for tag in script["hashtags"] if isinstance(tag, str)][:12]
    return script


def script_quality_score(script: dict[str, Any], duration_seconds: int) -> dict[str, Any]:
    checks = []
    score = 100
    narration = narration_from_script(script)
    words = [token for token in narration.replace("\n", " ").split(" ") if token.strip()]
    minimum, maximum = estimate_word_budget(duration_seconds)

    def fail(name: str, penalty: int, detail: str):
        nonlocal score
        score -= penalty
        checks.append({"name": name, "passed": False, "detail": detail})

    def ok(name: str, detail: str = ""):
        checks.append({"name": name, "passed": True, "detail": detail})

    for section in REQUIRED_SECTIONS:
        if str(script.get(section, "")).strip():
            ok(f"section_{section}")
        else:
            fail(f"section_{section}", 12, "missing")

    ratio = telugu_ratio(narration)
    if ratio >= 0.35:
        ok("telugu_ratio", f"{ratio:.2f}")
    else:
        fail("telugu_ratio", 25, f"{ratio:.2f}")

    if minimum <= len(words) <= maximum + 40:
        ok("word_budget", f"{len(words)} words")
    else:
        fail("word_budget", 15, f"{len(words)} words; expected {minimum}-{maximum}")

    hook = str(script.get("hook") or "")
    if len(hook) >= 8:
        ok("engaging_hook")
    else:
        fail("engaging_hook", 10, "hook too short")

    if str(script.get("example") or "").strip():
        ok("has_example")
    else:
        fail("has_example", 10, "missing example")

    clickbait = bool(re.search(r"(100%|guaranteed|secret trick|never tell you)", narration, re.I))
    if clickbait:
        fail("no_misleading_claims", 20, "possible misleading phrasing")
    else:
        ok("no_misleading_claims")

    score = max(0, min(100, score))
    return {"score": score, "checks": checks, "word_count": len(words), "telugu_ratio": ratio}


async def generate_content_experiments(db, video_id, script: dict[str, Any]) -> dict[str, Any]:
    doc = {
        "video_id": video_id,
        "hook_alternatives": script.get("hook_alternatives") or [],
        "selected_hook": script.get("selected_hook") or script.get("hook"),
        "title_candidates": script.get("title_candidates") or [],
        "selected_title": script.get("selected_title") or script.get("title"),
        "thumbnail_headline": script.get("thumbnail_headline"),
        "thumbnail_instructions": script.get("thumbnail_instructions"),
        "script_quality": script.get("quality") or {},
        "created_at": utcnow(),
    }
    result = await db.content_experiments.insert_one(doc)
    doc["_id"] = result.inserted_id
    return doc
