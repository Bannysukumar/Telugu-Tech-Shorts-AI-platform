from __future__ import annotations

from typing import Any

from app.ai.script_generator import scenes_from_script
from app.video.visualizers.dispatch import resolve_visual_type


def enrich_scenes(script: dict[str, Any], category: str) -> list[dict[str, Any]]:
    """Attach visual_type / animation metadata to each scene for the renderer."""
    scenes = script.get("scenes") or scenes_from_script(script)
    topic = str(script.get("topic") or script.get("title") or "")
    enriched = []
    for index, scene in enumerate(scenes, start=1):
        body = str(scene.get("body") or "")
        visual_type = resolve_visual_type(category, str(scene.get("type") or ""), topic, body)
        item = {
            **scene,
            "scene_id": index,
            "topic": topic,
            "category": category,
            "visual_type": visual_type,
            "animation": "slide_and_fade",
            "visual_elements": _elements_for(visual_type, scene.get("type")),
            "caption": body[:120],
        }
        enriched.append(item)
    script["scenes"] = enriched
    return enriched


def _elements_for(visual_type: str, scene_type: str | None) -> list[str]:
    catalog = {
        "programming": ["code editor", "line highlight", "variable panel", "output"],
        "git": ["commit graph", "branch", "merge", "terminal"],
        "blockchain": ["blocks", "hash links", "wallet transfer"],
        "ai": ["neural network", "signal pulse", "prediction panel"],
        "security": ["auth stages", "encryption", "shield"],
        "web": ["client phone", "API cloud", "server", "JSON packet"],
        "general": ["step cards", "flow arrows", "topic badge"],
    }
    return catalog.get(visual_type, catalog["general"])
