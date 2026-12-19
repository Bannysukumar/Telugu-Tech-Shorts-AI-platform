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


SYSTEM_PROMPT = """You are an expert Telugu technology educator writing original YouTube Shorts narration.
Return ONLY valid JSON.
Rules:
- Write natural spoken Telugu.
- Keep important technical terms in English when that improves understanding.
- Never invent version-specific, pricing, security, or current-event claims.
- Teach only stable fundamentals.
- Do not copy the sample wording from the user prompt.
- Keep the narration concise enough for the requested duration.
JSON schema:
{
  "title": "short English or mixed title",
  "telugu_title": "Telugu headline",
  "hook": "...",
  "introduction": "...",
  "definition": "...",
  "analogy": "...",
  "explanation": "...",
  "example": "...",
  "code_example": "optional short code or empty string",
  "summary": "...",
  "cta": "...",
  "description": "YouTube description in Telugu/English mix",
  "hashtags": ["#TeluguTech", "#Shorts"],
  "keywords": ["Git", "version control"],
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
    if include_code and not str(script.get("code_example", "")).strip():
        script["code_example"] = str(script.get("example", ""))[:280]
    script["narration"] = narration
    script["word_count"] = len(words)
    if not script.get("title"):
        script["title"] = script.get("telugu_title") or "Telugu Tech Short"
    if not isinstance(script.get("hashtags"), list) or not script["hashtags"]:
        script["hashtags"] = ["#TeluguTech", "#Shorts", "#Education"]
    if not isinstance(script.get("scenes"), list) or len(script["scenes"]) < 6:
        script["scenes"] = _default_scenes(script)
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
        retries: int = 3,
    ) -> dict[str, Any]:
        research = await maybe_research(topic)
        avoid = "\n".join(previous_explanations or [])[:1500]
        prompt = f"""
Create an original Telugu educational Shorts script.
Topic: {topic}
Category: {category}
Difficulty: {difficulty}
Target duration seconds: {duration_seconds}
Maximum narration words: {estimate_word_budget(duration_seconds)[1]}
Keep the spoken script close to the target duration.
Include code example: {include_code}
Research status: {research}
Previous explanations to avoid repeating:
{avoid or "None"}
"""
        last_error: Exception | None = None
        for _ in range(retries):
            try:
                raw = await self.client.generate_json(prompt, SYSTEM_PROMPT)
                script = validate_script(raw, duration_seconds, include_code)
                script["research"] = research
                script["topic"] = topic
                script["category"] = category
                script["difficulty"] = difficulty
                script["duration_seconds"] = duration_seconds
                return script
            except Exception as exc:
                last_error = exc
        raise AppError(f"Script generation failed after retries: {last_error}", status_code=502, code="script_generation_failed")
