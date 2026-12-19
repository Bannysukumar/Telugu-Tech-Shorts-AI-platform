from __future__ import annotations

from PIL import ImageDraw

from app.video.theme import Theme
from app.video.visualizers import ai, blockchain, general, git, programming, security, web


def resolve_visual_type(category: str, scene_type: str, topic: str = "", body: str = "") -> str:
    text = f"{category} {topic} {body}".lower()
    if any(k in text for k in ("git", "github", "commit", "branch", "merge", "pull request")):
        return "git"
    if any(k in text for k in ("blockchain", "web3", "crypto", "hash", "wallet", "smart contract")):
        return "blockchain"
    if any(k in text for k in ("ai", "neural", "chatgpt", "llm", "machine learning", "model")):
        return "ai"
    if any(k in text for k in ("security", "encrypt", "password", "oauth", "firewall", "cyber")):
        return "security"
    if any(k in text for k in ("api", "http", "html", "css", "react", "browser", "server", "json", "web")):
        return "web"
    if any(k in text for k in ("python", "java", "javascript", "loop", "function", "code", "programming", "variable")):
        return "programming"
    mapping = {
        "Programming": "programming",
        "Git/GitHub": "git",
        "Web development": "web",
        "Artificial intelligence": "ai",
        "Cybersecurity": "security",
        "Blockchain": "blockchain",
        "Cloud computing": "web",
        "DevOps": "git",
        "Databases": "web",
        "Networking": "security",
        "Computer science": "programming",
        "Software engineering": "programming",
    }
    return mapping.get(category, "general")


def draw_visualization(
    draw: ImageDraw.ImageDraw,
    *,
    theme: Theme,
    width: int,
    height: int,
    visual_type: str,
    scene_type: str,
    t: float,
    topic: str,
    body: str,
    code_text: str = "",
) -> None:
    """Draw a dominant animated visualization in the upper/mid canvas."""
    # Leave room for brand bar (~100) and optional caption card at bottom (~420).
    region = (48, 120, width - 48, height - 420)
    handlers = {
        "programming": programming.draw,
        "git": git.draw,
        "blockchain": blockchain.draw,
        "ai": ai.draw,
        "security": security.draw,
        "web": web.draw,
        "general": general.draw,
    }
    handler = handlers.get(visual_type, general.draw)
    handler(
        draw,
        theme=theme,
        region=region,
        scene_type=scene_type,
        t=t,
        topic=topic,
        body=body,
        code_text=code_text,
    )
