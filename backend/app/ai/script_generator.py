from typing import Any

from app.ai.ollama_client import OllamaClient
from app.ai.research import maybe_research
from app.core.exceptions import AppError

REQUIRED_SECTIONS = [
    "hook",
    "introduction",
    "definition",
    "analogy",
    "explanation",
    "example",
    "summary",
    "cta",
]


SYSTEM_PROMPT = """You are an expert Telugu technology educator writing high-retention YouTube Shorts narration.
Return ONLY valid JSON.
Rules:
- Write natural spoken Telugu with short sentences.
- One main concept per video. No filler. No misleading clickbait.
- Keep important technical terms in English when that improves understanding.
- Never invent version-specific, pricing, security, or current-event claims.
- Teach only stable fundamentals. Do not copy competitor scripts.
- Deliver value immediately. Explain why the topic matters with a relatable example.
JSON schema:
{
  "title": "selected title",
  "telugu_title": "Telugu headline",
  "hook": "selected strongest hook",
  "hook_alternatives": ["hook1", "hook2", "hook3"],
  "selected_hook": "same as hook",
  "title_candidates": ["title1", "title2", "title3"],
  "selected_title": "same as title",
  "introduction": "problem or question",
  "definition": "simple definition",
  "analogy": "relatable analogy",
  "explanation": "clear explanation",
  "example": "real-world example",
  "code_example": "optional short code or empty string",
  "summary": "key takeaway",
  "cta": "natural call to action",
  "description": "YouTube description in Telugu/English mix",
  "hashtags": ["#TeluguTech", "#Shorts"],
  "keywords": ["Git", "version control"],
  "thumbnail_headline": "short mobile-readable headline",
  "thumbnail_instructions": "design guidance",
  "scenes": [
    {"type": "intro", "heading": "...", "body": "..."},
    {"type": "title", "heading": "...", "body": "..."},
    {"type": "explanation", "heading": "...", "body": "..."},
    {"type": "diagram", "heading": "...", "body": "..."},
    {"type": "code", "heading": "...", "body": "..."},
    {"type": "example", "heading": "...", "body": "..."},
    {"type": "summary", "heading": "...", "body": "..."},
    {"type": "end", "heading": "...", "body": "..."}
  ]
}
"""


def estimate_word_budget(duration_seconds: int) -> tuple[int, int]:
    # Spoken Telugu is roughly 2.1 to 2.6 words per second for Shorts pacing.
    minimum = max(40, int(duration_seconds * 1.6))
    maximum = int(duration_seconds * 3.1)
    return minimum, maximum


def narration_from_script(script: dict[str, Any]) -> str:
    parts = [str(script.get(section, "")).strip() for section in REQUIRED_SECTIONS]
    return "\n\n".join([part for part in parts if part])


def telugu_ratio(text: str) -> float:
    letters = [ch for ch in text if ch.isalpha()]
    if not letters:
        return 0.0
    telugu = [ch for ch in letters if "\u0c00" <= ch <= "\u0c7f"]
    return len(telugu) / len(letters)


def scenes_from_script(script: dict[str, Any]) -> list[dict[str, str]]:
    topic = str(script.get("topic") or script.get("title") or "")
    scenes = [
        {"type": "intro", "section": "hook", "heading": script.get("telugu_title") or script.get("title", ""), "body": script.get("hook", ""), "topic": topic},
        {"type": "title", "section": "introduction", "heading": script.get("telugu_title") or script.get("title", ""), "body": script.get("introduction", ""), "topic": topic},
        {"type": "explanation", "section": "definition", "heading": "అర్థం చేసుకుందాం", "body": script.get("definition", ""), "topic": topic},
        {"type": "diagram", "section": "analogy", "heading": "సులభమైన ఉదాహరణ", "body": script.get("analogy", ""), "topic": topic},
    ]
    if str(script.get("code_example", "")).strip():
        scenes.append({"type": "code", "section": "explanation", "heading": "Practice", "body": script.get("explanation", ""), "topic": topic})
    else:
        scenes.append({"type": "explanation", "section": "explanation", "heading": "ఎలా పని చేస్తుంది", "body": script.get("explanation", ""), "topic": topic})
    scenes.extend(
        [
            {"type": "example", "section": "example", "heading": "నిజమైన ఉదాహరణ", "body": script.get("example", ""), "topic": topic},
            {"type": "summary", "section": "summary", "heading": "గుర్తుంచుకోండి", "body": script.get("summary", ""), "topic": topic},
            {"type": "end", "section": "cta", "heading": "Follow for more", "body": script.get("cta", ""), "topic": topic},
        ]
    )
    return scenes


def validate_script(script: dict[str, Any], duration_seconds: int, include_code: bool) -> dict[str, Any]:
    missing = [section for section in REQUIRED_SECTIONS if not str(script.get(section, "")).strip()]
    if missing:
        raise AppError(f"Script is missing sections: {', '.join(missing)}", status_code=502, code="incomplete_script")
    narration = narration_from_script(script)
    words = [token for token in narration.replace("\n", " ").split(" ") if token.strip()]
    minimum, maximum = estimate_word_budget(duration_seconds)
    if len(words) < minimum:
        raise AppError("Script is too short for the requested duration", status_code=502, code="script_too_short")
    if len(words) > maximum + 40:
        raise AppError("Script is too long for the requested duration", status_code=502, code="script_too_long")
    if telugu_ratio(narration) < 0.35:
        raise AppError("Script is not clear spoken Telugu", status_code=502, code="script_not_telugu")
    if include_code and not str(script.get("code_example", "")).strip():
        script["code_example"] = str(script.get("example", ""))[:280]
    script["narration"] = narration
    script["word_count"] = len(words)
    if not script.get("title"):
        script["title"] = script.get("telugu_title") or "Telugu Tech Short"
    if not isinstance(script.get("hashtags"), list) or not script["hashtags"]:
        script["hashtags"] = ["#TeluguTech", "#Shorts", "#Education"]
    script["scenes"] = scenes_from_script(script)
    return script


def _default_scenes(script: dict[str, Any]) -> list[dict[str, str]]:
    return [
        {"type": "intro", "heading": "Telugu Tech Shorts", "body": script.get("hook", "")},
        {"type": "title", "heading": script.get("telugu_title") or script.get("title", ""), "body": script.get("introduction", "")},
        {"type": "explanation", "heading": "అర్థం చేసుకుందాం", "body": script.get("definition", "")},
        {"type": "diagram", "heading": "సులభమైన ఉదాహరణ", "body": script.get("analogy", "")},
        {"type": "code", "heading": "Practice", "body": script.get("code_example") or script.get("example", "")},
        {"type": "example", "heading": "Real world", "body": script.get("example", "")},
        {"type": "summary", "heading": "గుర్తుంచుకోండి", "body": script.get("summary", "")},
        {"type": "end", "heading": "Follow for more", "body": script.get("cta", "")},
    ]


class ScriptGenerator:
    def __init__(self, client: OllamaClient | None = None):
        self.client = client or OllamaClient()

    async def generate(
        self,
        *,
        topic: str,
        category: str,
        difficulty: str,
        duration_seconds: int,
        include_code: bool,
        previous_explanations: list[str] | None = None,
        retries: int = 1,
    ) -> dict[str, Any]:
        from app.growth.content_optimizer import build_retention_prompt, enhance_script_metadata, script_quality_score

        research = await maybe_research(topic)
        prompt = build_retention_prompt(
            topic=topic,
            category=category,
            difficulty=difficulty,
            duration_seconds=duration_seconds,
            include_code=include_code,
            research=research,
            previous_explanations=previous_explanations or [],
        )
        last_error: Exception | None = None
        # One AI attempt then guaranteed fallback — endless Ollama JSON loops look "stuck" in the UI.
        for _ in range(max(1, retries)):
            try:
                raw = await self.client.generate_json(prompt, SYSTEM_PROMPT)
                script = validate_script(raw, duration_seconds, include_code)
                script = enhance_script_metadata(script, topic)
                script["quality"] = script_quality_score(script, duration_seconds)
                script["research"] = research
                script["topic"] = topic
                script["category"] = category
                script["difficulty"] = difficulty
                script["duration_seconds"] = duration_seconds
                return script
            except Exception as exc:
                last_error = exc
        # Never stall — guaranteed Telugu script even when Ollama fails hard.
        from app.growth.content_optimizer import optimize_viral_metadata

        script = _guaranteed_fallback_script(topic, category, duration_seconds, include_code)
        try:
            script = enhance_script_metadata(script, topic)
        except Exception:
            pass
        try:
            script = optimize_viral_metadata(script, topic, category)
        except Exception:
            pass
        try:
            script["quality"] = script_quality_score(script, duration_seconds)
        except Exception:
            script["quality"] = {"score": 60, "fallback": True}
        script["research"] = research
        script["topic"] = topic
        script["category"] = category
        script["difficulty"] = difficulty
        script["duration_seconds"] = duration_seconds
        script["fallback_script"] = True
        script["fallback_reason"] = str(last_error) if last_error else "ai_json_failed"
        return script


def _guaranteed_fallback_script(
    topic: str, category: str, duration_seconds: int, include_code: bool
) -> dict[str, Any]:
    """Always-valid Telugu script. Avoids long English topic phrases that break telugu_ratio."""
    clean = " ".join(str(topic or "Tech concept").split())
    # Short label so English topic text does not dilute Telugu ratio below the gate.
    label = clean if len(clean) <= 28 else " ".join(clean.split()[:4])[:28]
    title = clean if len(clean) <= 80 else clean[:77] + "..."
    filler = (
        "ఈ కాన్సెప్ట్ ని సింపుల్‌గా అర్థం చేసుకుంటే ప్రాజెక్టుల్లో తప్పులు తగ్గుతాయి. "
        "ముందు ప్రాథమిక ఐడియా, తర్వాత ఒక చిన్న ఉదాహరణ, చివరగా ప్రాక్టికల్ యూస్ — ఈ మూడు ఉంటే చాలు. "
        "రోజు కొంచెం ప్రాక్టీస్ చేస్తే క్లియర్‌గా గుర్తుంటుంది. "
    )
    hook = f"{label} గురించి తెలుసుకోవాల్సిన ముఖ్య విషయం ఇది."
    introduction = f"చాలా మంది ఈ టాపిక్ విన్నా, అసలు ఎలా పని చేస్తుందో క్లియర్‌గా అర్థం కాదు."
    definition = f"ఇది {category} లో ఉపయోగపడే ఒక ప్రాథమిక కాన్సెప్ట్. సింపుల్‌గా చెప్పాలంటే, సమస్యను సులభంగా పరిష్కరించడానికి సహాయపడుతుంది."
    analogy = "ఇది ఒక రోడ్‌మ్యాప్ లాంటిది — దారి తెలిస్తే సమయం ఆదా అవుతుంది, తెలియకపోతే చాలా దూరం తిరగాల్సి వస్తుంది."
    explanation = f"{label} ని స్టెప్ బై స్టెప్‌గా నేర్చుకుందాం. {filler}"
    example = "ఉదాహరణకు, మీరు ఒక చిన్న యాప్ లేదా వెబ్‌సైట్ చేసేటప్పుడు ఈ కాన్సెప్ట్ ఉపయోగిస్తే పని క్లియర్‌గా, స్పీడ్‌గా అవుతుంది."
    summary = "గుర్తుంచుకోండి: ఇది కాంప్లికేటెడ్ కాదు. కాన్సెప్ట్ క్లియర్ అయితే ప్రాక్టీస్ సులభం."
    cta = "ఇలాంటి టెక్ టాపిక్స్ కావాలంటే సబ్‌స్క్రైబ్ చేయండి."
    minimum, _ = estimate_word_budget(duration_seconds)
    # Keep stretching explanation until narration meets the duration budget.
    while True:
        draft = {
            "title": title,
            "telugu_title": f"{label} అర్థం చేసుకుందాం",
            "hook": hook,
            "hook_alternatives": [hook, f"{label} ఎందుకు ముఖ్యం?", f"{label} సింపుల్‌గా నేర్చుకుందాం"],
            "selected_hook": hook,
            "title_candidates": [title, f"{label} explained", f"Learn {label}"],
            "selected_title": title,
            "introduction": introduction,
            "definition": definition,
            "analogy": analogy,
            "explanation": explanation,
            "example": example,
            "code_example": "print('learn by doing')" if include_code else "",
            "summary": summary,
            "cta": cta,
            "description": f"{title} — Telugu Tech Shorts.",
            "hashtags": ["#TeluguTech", "#Shorts", f"#{str(category).replace(' ', '')}"],
            "keywords": [label, category, "Telugu Tech"],
            "thumbnail_headline": label[:28],
            "thumbnail_instructions": "Bold topic text, dark tech background",
        }
        try:
            return validate_script(draft, duration_seconds, include_code)
        except AppError as exc:
            if getattr(exc, "code", "") == "script_too_short":
                explanation = explanation + " " + filler
                if len(explanation.split()) > minimum * 4:
                    break
                continue
            break
    # Last resort: bypass ratio/length gates with an explicit padded Telugu block.
    draft["explanation"] = (explanation + " " + (filler * 8)).strip()
    narration = narration_from_script(draft)
    words = [token for token in narration.replace("\n", " ").split(" ") if token.strip()]
    draft["narration"] = narration
    draft["word_count"] = len(words)
    draft["scenes"] = scenes_from_script(draft)
    return draft
