from __future__ import annotations

from typing import Any


def _clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    return max(low, min(high, value))


def score_topic(
    candidate: dict[str, Any],
    *,
    category_performance: dict[str, Any] | None = None,
    channel_topic_boosts: dict[str, float] | None = None,
    recent_category_counts: dict[str, int] | None = None,
) -> dict[str, Any]:
    """
    Score a topic opportunity from 0 to 100 using available evidence.
    Missing evidence contributes neutrally — never invents search interest.
    """
    title = str(candidate.get("title") or "")
    category = str(candidate.get("category") or "Programming")
    sources = candidate.get("sources") or []
    method = candidate.get("discovery_method") or "unknown"
    difficulty = candidate.get("difficulty") or "beginner"

    search_interest = 35.0
    if any((s.get("name") or "").startswith("Google Trends") for s in sources):
        search_interest = 72.0
    elif any("YouTube" in (s.get("name") or "") for s in sources):
        search_interest = 64.0
    elif any("GitHub" in (s.get("name") or "") for s in sources):
        search_interest = 58.0
    elif any("Hacker News" in (s.get("name") or "") or "Dev.to" in (s.get("name") or "") for s in sources):
        search_interest = 55.0
    elif method == "evergreen_generation":
        search_interest = 42.0

    recent_popularity = 40.0 + min(20.0, len(sources) * 5.0)
    if method == "evergreen_generation":
        recent_popularity = 35.0

    beginner_fit = 85.0 if difficulty == "beginner" else 55.0
    if title.lower().startswith("what is") or "explained" in title.lower() or "beginners" in title.lower():
        beginner_fit = min(100.0, beginner_fit + 10.0)

    educational_value = 80.0
    curiosity = 70.0 if "?" in title or "why" in title.lower() or "how" in title.lower() else 55.0
    practical = 75.0 if any(word in title.lower() for word in ("how", "why", "works", "use", "matters")) else 60.0

    # Competition heuristic: very generic mega-topics get a mild saturation penalty.
    saturation_penalty = 0.0
    mega = {"python", "javascript", "ai", "chatgpt", "docker", "react"}
    tokens = set(title.lower().replace("?", "").split())
    if tokens & mega and method != "evergreen_generation":
        saturation_penalty = 8.0
    competition = _clamp(70.0 - saturation_penalty)

    channel_boost = 0.0
    if channel_topic_boosts:
        for key, boost in channel_topic_boosts.items():
            if key and key.lower() in title.lower():
                channel_boost = max(channel_boost, float(boost))

    category_boost = 0.0
    if category_performance and category in category_performance:
        perf = category_performance[category]
        avg_views = float(perf.get("avg_views") or 0)
        sample = int(perf.get("sample_size") or 0)
        if sample >= 3 and avg_views > 0:
            category_boost = min(12.0, avg_views / 50.0)

    diversity_penalty = 0.0
    if recent_category_counts:
        recent = int(recent_category_counts.get(category) or 0)
        if recent >= 2:
            diversity_penalty = 10.0 * (recent - 1)

    sixty_second_fit = 90.0 if len(title) <= 60 else 70.0
    evergreen = 75.0 if method == "evergreen_generation" else 55.0

    weighted = (
        search_interest * 0.18
        + recent_popularity * 0.12
        + beginner_fit * 0.16
        + educational_value * 0.12
        + curiosity * 0.10
        + practical * 0.10
        + competition * 0.08
        + sixty_second_fit * 0.08
        + evergreen * 0.06
        + category_boost
        + channel_boost
        - diversity_penalty
    )
    score = round(_clamp(weighted), 2)

    reasons = [
        f"search_interest={search_interest:.0f}",
        f"beginner_fit={beginner_fit:.0f}",
        f"sources={len(sources)}",
        f"method={method}",
    ]
    if diversity_penalty:
        reasons.append(f"diversity_penalty=-{diversity_penalty:.0f}")
    if category_boost:
        reasons.append(f"category_boost=+{category_boost:.1f}")

    return {
        "score": score,
        "components": {
            "search_interest": search_interest,
            "recent_popularity": recent_popularity,
            "beginner_fit": beginner_fit,
            "educational_value": educational_value,
            "curiosity": curiosity,
            "practical_usefulness": practical,
            "competition": competition,
            "sixty_second_fit": sixty_second_fit,
            "evergreen_potential": evergreen,
            "category_boost": category_boost,
            "channel_boost": channel_boost,
            "diversity_penalty": diversity_penalty,
        },
        "reason": "; ".join(reasons),
        "provisional": method == "evergreen_generation" or not sources,
    }


def rank_candidates(candidates: list[dict[str, Any]], **kwargs) -> list[dict[str, Any]]:
    ranked = []
    for item in candidates:
        scored = score_topic(item, **kwargs)
        ranked.append({**item, **scored})
    ranked.sort(key=lambda row: row.get("score", 0), reverse=True)
    return ranked
