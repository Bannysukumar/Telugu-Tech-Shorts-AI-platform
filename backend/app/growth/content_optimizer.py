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


_BAD_TITLE_RE = re.compile(
    r"^(what is|how (can|do|to)|why (is|do|are)|explain|explained for beginners)\b",
    re.I,
)
_FILLER_RE = re.compile(
    r"\b(what is|how can one|how to|help improve|explained for beginners|for beginners|beginner guide|in 60 seconds|telugu tech shorts)\b",
    re.I,
)


_TECH_TERM_RE = re.compile(
    r"\b(API|APIs|REST|GraphQL|JSON|HTTP|HTTPS|JWT|OAuth|SQL|NoSQL|MongoDB|PostgreSQL|"
    r"Docker|Kubernetes|K8s|Linux|Git|GitHub|CI/?CD|DevOps|React|Next\.?js|Node\.?js|"
    r"Python|JavaScript|TypeScript|Java|Kotlin|Swift|Flutter|Android|iOS|"
    r"Blockchain|Bitcoin|Ethereum|NFT|Web3|Smart Contracts?|"
    r"Machine Learning|Deep Learning|Neural Networks?|LLM|GPT|RAG|Vector DB|"
    r"Cybersecurity|Firewall|XSS|CSRF|SQL Injection|Encryption|"
    r"Cloud|AWS|Azure|GCP|Serverless|Microservices?|Cache|Redis|"
    r"HTML|CSS|DOM|Webpack|Vite|Tailwind|Bootstrap|"
    r"Open Source|OpenAI|Creative Coding)\b",
    re.I,
)
_STOP_WORDS = {
    "a",
    "an",
    "the",
    "to",
    "of",
    "and",
    "or",
    "from",
    "for",
    "with",
    "one",
    "can",
    "help",
    "improve",
    "open",
    "how",
    "what",
    "why",
    "is",
    "are",
    "do",
    "does",
}


def clean_concept_label(topic: str, category: str = "") -> str:
    """Turn messy discovery titles into a short concept people can search for."""
    raw = " ".join(str(topic or "").split()).strip(" ?!.")
    # Prefer a known tech term when the discovery title is noisy.
    found = _TECH_TERM_RE.findall(raw)
    if found:
        # Keep original casing from the longest match.
        label = max(found, key=lambda item: len(str(item)))
        return str(label)[:40].strip()

    text = _FILLER_RE.sub(" ", raw)
    text = re.sub(r"\s+", " ", text).strip(" ?!.-")
    words = [w for w in text.split() if w and w.lower() not in _STOP_WORDS]
    # Drop leftover junk like single tiny tokens.
    words = [w for w in words if len(w) > 2][:4]
    label = " ".join(words)[:40].strip()
    if len(label) < 3:
        cat = str(category or "Tech").strip() or "Tech"
        return f"{cat} Basics"[:40]
    return label


def _title_is_weak(title: str, concept: str) -> bool:
    t = (title or "").strip()
    if len(t) < 12 or len(t) > 95:
        return True
    if _BAD_TITLE_RE.search(t):
        return True
    # Raw topic pasted as title, or unfinished English question.
    if t.lower() == (concept or "").lower():
        return True
    if t.count("?") > 1:
        return True
    if re.search(r"\b(how can one|what is how|improve open)\b", t, re.I):
        return True
    return False


def build_viral_title_pack(concept: str, category: str) -> list[str]:
    c = concept.strip() or "Tech"
    cat = (category or "Tech").strip()
    pack = [
        f"{c} అంటే ఏమిటి? 60 సెకన్లలో 🔥",
        f"Beginners {c} ఎందుకు confuse అవుతారు?",
        f"{c} in 1 Minute | Telugu Tech",
        f"మీరు తప్పుగా అర్థం చేసుకున్న {c}",
        f"{c} Simple Explanation in Telugu",
        f"{cat}: {c} clarified for beginners",
    ]
    # Unique, YouTube-safe length
    seen: set[str] = set()
    out: list[str] = []
    for item in pack:
        cleaned = re.sub(r"\s+", " ", item).strip()[:95]
        key = cleaned.lower()
        if key in seen or _title_is_weak(cleaned, c):
            continue
        seen.add(key)
        out.append(cleaned)
        if len(out) >= 5:
            break
    if not out:
        out = [f"{c} అంటే ఏమిటి? | Telugu Shorts"]
    return out


def build_viral_description(
    *,
    concept: str,
    category: str,
    script: dict[str, Any],
    title: str,
) -> str:
    hook = str(script.get("selected_hook") or script.get("hook") or "").strip()
    definition = str(script.get("definition") or "").strip()
    takeaway = str(script.get("summary") or "").strip()
    example = str(script.get("example") or "").strip()
    lines = [
        f"🔥 {hook}" if hook else f"🔥 {concept} గురించి క్లియర్‌గా తెలుసుకోండి — Telugu Tech Shorts",
        "",
        f"📌 Topic: {concept}",
        f"📂 Category: {category}",
        "",
        "ఈ Short లో నేర్చుకుంటారు:",
        f"✅ {concept} అంటే ఏమిటి (simple Telugu)",
        "✅ Real-world example తో clarity",
        "✅ Beginner mistakes avoid చేయడం",
    ]
    if definition:
        lines.extend(["", "🧠 Quick idea:", definition[:220]])
    if example:
        lines.extend(["", "💡 Example:", example[:220]])
    if takeaway:
        lines.extend(["", "🎯 Takeaway:", takeaway[:180]])
    lines.extend(
        [
            "",
            "❤️ ఈ Short useful అయితే LIKE చేయండి",
            "💬 Comment లో మీ doubt రాయండి — next Short లో clarify చేస్తాం",
            "🔔 Subscribe + Bell — daily Telugu Tech Shorts",
            "↗️ Share చేయండి friends కి కూడా useful అవుతుంది",
            "",
            f"Title: {title}",
            "",
            "#TeluguTech #Shorts #Telugu #Education #Programming #LearnOnYouTube #TechShorts #Coding",
        ]
    )
    return "\n".join(lines).strip()


def build_viral_hashtags(concept: str, category: str) -> list[str]:
    base = [
        "#TeluguTech",
        "#Shorts",
        "#Telugu",
        "#Education",
        "#Programming",
        "#Coding",
        "#TechShorts",
        "#LearnOnYouTube",
        "#Beginners",
        "#AI",
    ]
    cat_tag = "#" + re.sub(r"[^A-Za-z0-9]", "", str(category or "Tech"))[:24]
    concept_tag = "#" + re.sub(r"[^A-Za-z0-9]", "", concept)[:24]
    tags = []
    for tag in base + [cat_tag, concept_tag]:
        if tag and tag != "#" and tag not in tags:
            tags.append(tag)
    return tags[:12]


def optimize_viral_metadata(script: dict[str, Any], topic: str, category: str = "") -> dict[str, Any]:
    """Dedicated viral packaging for YouTube title / description / hashtags / thumbnail."""
    concept = clean_concept_label(topic or script.get("topic") or "", category or script.get("category") or "")
    pack = build_viral_title_pack(concept, category or str(script.get("category") or "Tech"))
    current = str(script.get("selected_title") or script.get("title") or "").strip()
    if _title_is_weak(current, concept):
        selected = pack[0]
        candidates = pack
    else:
        selected = current[:95]
        candidates = [selected] + [t for t in pack if t.lower() != selected.lower()]
        candidates = candidates[:5]

    script["title_candidates"] = candidates
    script["selected_title"] = selected
    script["title"] = selected
    script["telugu_title"] = script.get("telugu_title") if not _title_is_weak(str(script.get("telugu_title") or ""), concept) else f"{concept} అర్థం చేసుకుందాం"
    script["thumbnail_headline"] = f"{concept}?"[:32]
    script["thumbnail_instructions"] = (
        "Huge bold concept word, dark navy background, neon accent, one icon, "
        "curiosity face-style energy without faces, mobile-first, high contrast."
    )
    script["hashtags"] = build_viral_hashtags(concept, category or str(script.get("category") or ""))
    script["keywords"] = list(
        dict.fromkeys(
            [
                concept,
                category or "Tech",
                "Telugu Tech",
                "Telugu Shorts",
                "beginner",
                "explained",
                *list(script.get("keywords") or []),
            ]
        )
    )[:16]
    script["description"] = build_viral_description(
        concept=concept,
        category=category or str(script.get("category") or "Tech"),
        script=script,
        title=selected,
    )
    script["concept_label"] = concept
    script["metadata_optimized"] = True
    return script


def enhance_script_metadata(script: dict[str, Any], topic: str) -> dict[str, Any]:
    """Ensure hook/title alternatives exist even if the model omitted them."""
    concept = clean_concept_label(topic, str(script.get("category") or ""))
    hook = str(script.get("hook") or "").strip()
    alternatives = script.get("hook_alternatives")
    if not isinstance(alternatives, list) or len(alternatives) < 3:
        alternatives = [
            hook or f"{concept} అంటే ఏమిటి?",
            f"ఈ ఒక్క విషయం తెలిస్తే {concept} clear అవుతుంది",
            f"Beginners {concept} ఎందుకు confuse అవుతారు?",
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

    script = optimize_viral_metadata(script, topic, str(script.get("category") or ""))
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
