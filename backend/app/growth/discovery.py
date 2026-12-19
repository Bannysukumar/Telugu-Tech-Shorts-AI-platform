from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from typing import Any
import httpx

from app.growth.constants import (
    BEGINNER_TOPIC_TEMPLATES,
    CATEGORY_KEYWORDS,
    GITHUB_SEARCH_QUERIES,
    RSS_FEEDS,
)
from app.utils.text import normalize_topic, topic_hash
from app.utils.time import utcnow


_TAG = re.compile(r"<[^>]+>")
_SUBJECT_CLEAN = re.compile(r"[^a-zA-Z0-9+#.\- ]+")


def infer_category(text: str, fallback: str = "Programming") -> str:
    lowered = (text or "").lower()
    best = fallback
    best_hits = 0
    for category, keywords in CATEGORY_KEYWORDS.items():
        hits = sum(1 for word in keywords if word in lowered)
        if hits > best_hits:
            best_hits = hits
            best = category
    return best


_QUESTION_LEAD = re.compile(
    r"^(how|what|why|when|where|who|which|can|should|could|would|is|are|do|does|did|help|anyone)\b",
    re.I,
)
_BAD_SUBJECT = re.compile(
    r"\b(ask hn|show hn|tell hn|hiring|who is hiring|remote|salary|layoff|meme|poll)\b",
    re.I,
)


def subject_from_title(title: str) -> str:
    text = _TAG.sub("", title or "").strip()
    text = re.sub(r"^(show hn|ask hn|tell hn):\s*", "", text, flags=re.I)
    text = _SUBJECT_CLEAN.sub(" ", text)
    text = re.sub(r"\s+", " ", text).strip()
    words = text.split()
    if len(words) > 6:
        text = " ".join(words[:6])
    return text[:80]


def is_teachable_subject(subject: str) -> bool:
    """Reject conversational / Ask-HN phrases that make nonsense Shorts topics."""
    text = (subject or "").strip()
    if len(text) < 3 or len(text) > 60:
        return False
    words = text.split()
    if len(words) < 1 or len(words) > 5:
        return False
    if _BAD_SUBJECT.search(text):
        return False
    if _QUESTION_LEAD.search(text):
        return False
    # Prefer subjects that look like a tech noun/phrase (letter or #/+).
    if not re.search(r"[A-Za-z#+\.]", text):
        return False
    return True


def educational_topics_from_subject(subject: str, category: str, source: str, evidence: str) -> list[dict[str, Any]]:
    subject = subject_from_title(subject)
    if not is_teachable_subject(subject):
        return []
    ideas: list[dict[str, Any]] = []
    for template in BEGINNER_TOPIC_TEMPLATES[:3]:
        title = template.format(subject=subject)
        ideas.append(
            {
                "title": title,
                "category": category,
                "difficulty": "beginner",
                "expected_audience": "Telugu-speaking technology beginners",
                "sources": [{"name": source, "evidence": evidence[:400]}],
                "discovery_method": "research",
                "topic_hash": topic_hash(title),
                "normalized_title": normalize_topic(title),
            }
        )
    return ideas


async def fetch_rss_topics(client: httpx.AsyncClient, limit_per_feed: int = 8) -> list[dict[str, Any]]:
    discovered: list[dict[str, Any]] = []
    for feed in RSS_FEEDS:
        try:
            response = await client.get(feed["url"], follow_redirects=True)
            response.raise_for_status()
            root = ET.fromstring(response.text)
        except Exception:
            continue
        items = root.findall(".//item") or root.findall(".//{http://www.w3.org/2005/Atom}entry")
        for item in items[:limit_per_feed]:
            title_el = item.find("title")
            if title_el is None:
                title_el = item.find("{http://www.w3.org/2005/Atom}title")
            link_el = item.find("link")
            if link_el is None:
                link_el = item.find("{http://www.w3.org/2005/Atom}link")
            title = (title_el.text or "").strip() if title_el is not None else ""
            link = ""
            if link_el is not None:
                link = (link_el.get("href") or link_el.text or "").strip()
            if not title:
                continue
            category = infer_category(title, feed["category_hint"])
            evidence = f"{feed['name']}: {title}" + (f" ({link})" if link else "")
            discovered.extend(educational_topics_from_subject(title, category, feed["name"], evidence))
    return discovered


async def fetch_github_topics(client: httpx.AsyncClient) -> list[dict[str, Any]]:
    discovered: list[dict[str, Any]] = []
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "telugu-tech-shorts-ai"}
    for query in GITHUB_SEARCH_QUERIES:
        try:
            response = await client.get(
                "https://api.github.com/search/repositories",
                params={"q": query, "sort": "stars", "order": "desc", "per_page": 5},
                headers=headers,
            )
            if response.status_code == 403:
                break
            response.raise_for_status()
            payload = response.json()
        except Exception:
            continue
        for repo in payload.get("items") or []:
            name = str(repo.get("name") or "").replace("-", " ").replace("_", " ")
            full_name = repo.get("full_name") or name
            stars = repo.get("stargazers_count")
            description = repo.get("description") or ""
            category = infer_category(f"{name} {description}", "Programming")
            evidence = f"GitHub search '{query}': {full_name}"
            if stars is not None:
                evidence += f" ({stars} stars)"
            discovered.extend(educational_topics_from_subject(name, category, "GitHub Trending Search", evidence))
    return discovered


async def fetch_youtube_search_topics(youtube_client, queries: list[str] | None = None) -> list[dict[str, Any]]:
    """Uses YouTube Data API search when OAuth is connected. Returns empty list if unavailable."""
    queries = queries or [
        "what is api for beginners",
        "python basics telugu",
        "git explained",
        "docker tutorial short",
        "chatgpt for beginners",
    ]
    discovered: list[dict[str, Any]] = []
    try:
        credentials = await youtube_client._credentials()
    except Exception:
        return []
    try:
        from googleapiclient.discovery import build

        youtube = build("youtube", "v3", credentials=credentials, cache_discovery=False)
        for query in queries:
            try:
                response = youtube.search().list(part="snippet", q=query, type="video", maxResults=5, relevanceLanguage="en").execute()
            except Exception:
                continue
            for item in response.get("items") or []:
                snippet = item.get("snippet") or {}
                title = snippet.get("title") or ""
                video_id = (item.get("id") or {}).get("videoId") or ""
                if not title:
                    continue
                category = infer_category(title)
                evidence = f"YouTube search '{query}': {title}"
                if video_id:
                    evidence += f" (https://www.youtube.com/watch?v={video_id})"
                discovered.extend(educational_topics_from_subject(title, category, "YouTube Search API", evidence))
    except Exception:
        return discovered
    return discovered


async def fetch_google_trends_topics(client: httpx.AsyncClient) -> list[dict[str, Any]]:
    """
    Best-effort Google Trends daily RSS for India. If the feed is unavailable,
    returns an empty list — never invents trending claims.
    """
    url = "https://trends.google.com/trending/rss?geo=IN"
    discovered: list[dict[str, Any]] = []
    try:
        response = await client.get(url, follow_redirects=True, headers={"User-Agent": "telugu-tech-shorts-ai"})
        if response.status_code >= 400:
            return []
        root = ET.fromstring(response.text)
    except Exception:
        return []
    for item in root.findall(".//item")[:15]:
        title_el = item.find("title")
        title = (title_el.text or "").strip() if title_el is not None else ""
        if not title:
            continue
        category = infer_category(title)
        # Only keep technology-adjacent trend titles.
        if category == "Programming" and not any(k in title.lower() for k in sum(CATEGORY_KEYWORDS.values(), [])):
            continue
        evidence = f"Google Trends India RSS: {title}"
        discovered.extend(educational_topics_from_subject(title, category, "Google Trends RSS", evidence))
    return discovered


def generate_original_ideas(existing_hashes: set[str]) -> list[dict[str, Any]]:
    """Fallback educational ideas grounded in evergreen fundamentals — not claimed as trending."""
    evergreen = [
        ("API", "Web development"),
        ("REST API", "Web development"),
        ("JSON", "Web development"),
        ("HTTP status codes", "Networking"),
        ("Git commit", "Git/GitHub"),
        ("Docker container", "DevOps"),
        ("SQL JOIN", "Databases"),
        ("Environment variables", "Software engineering"),
        ("OAuth", "Cybersecurity"),
        ("Recursion", "Computer science"),
        ("Hash map", "Computer science"),
        ("CI/CD", "DevOps"),
        ("Cloud storage", "Cloud computing"),
        ("Prompt engineering", "Artificial intelligence"),
        ("JavaScript promises", "Programming"),
        ("Python list vs tuple", "Programming"),
        ("Linux permissions", "Computer science"),
        ("DNS", "Networking"),
        ("Indexes in databases", "Databases"),
        ("Unit testing", "Software engineering"),
    ]
    ideas: list[dict[str, Any]] = []
    for subject, category in evergreen:
        for template in BEGINNER_TOPIC_TEMPLATES[:2]:
            title = template.format(subject=subject)
            hashed = topic_hash(title)
            if hashed in existing_hashes:
                continue
            ideas.append(
                {
                    "title": title,
                    "category": category,
                    "difficulty": "beginner",
                    "expected_audience": "Telugu-speaking technology beginners",
                    "sources": [
                        {
                            "name": "Evergreen curriculum",
                            "evidence": f"Stable educational fundamental: {subject}. Not claimed as currently trending.",
                        }
                    ],
                    "discovery_method": "evergreen_generation",
                    "topic_hash": hashed,
                    "normalized_title": normalize_topic(title),
                }
            )
    return ideas


async def research_topic_opportunities(*, youtube_client=None) -> dict[str, Any]:
    sources_used: list[str] = []
    candidates: list[dict[str, Any]] = []
    async with httpx.AsyncClient(timeout=20) as client:
        rss = await fetch_rss_topics(client)
        if rss:
            sources_used.append("rss")
            candidates.extend(rss)
        github = await fetch_github_topics(client)
        if github:
            sources_used.append("github")
            candidates.extend(github)
        trends = await fetch_google_trends_topics(client)
        if trends:
            sources_used.append("google_trends_rss")
            candidates.extend(trends)
    if youtube_client is not None:
        yt = await fetch_youtube_search_topics(youtube_client)
        if yt:
            sources_used.append("youtube_search")
            candidates.extend(yt)

    # Deduplicate by topic_hash within this research pass
    unique: dict[str, dict[str, Any]] = {}
    for item in candidates:
        hashed = item["topic_hash"]
        if hashed not in unique:
            unique[hashed] = item
        else:
            unique[hashed]["sources"].extend(item.get("sources") or [])
    return {
        "candidates": list(unique.values()),
        "sources_used": sources_used,
        "researched_at": utcnow(),
        "unavailable_note": None
        if sources_used
        else "No external research source returned evidence. Falling back to evergreen educational ideas only.",
    }
