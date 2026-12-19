from typing import Any

import httpx

from app.services.settings_service import SettingsService


async def maybe_research(topic: str) -> dict[str, Any]:
    enabled = False
    source = ""
    try:
        settings = SettingsService()
        enabled = bool(await settings.get_value("research_enabled", False))
        source = str(await settings.get_value("research_source_url", "") or "").strip()
    except Exception:
        enabled = False
        source = ""
    if not enabled or not source:
        return {
            "researched": False,
            "notes": "No external research source is configured. Script facts are limited to stable, widely taught fundamentals.",
            "sources": [],
        }
    try:
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.get(source, params={"q": topic})
            response.raise_for_status()
            snippet = response.text[:4000]
        return {
            "researched": True,
            "notes": snippet,
            "sources": [source],
        }
    except Exception as exc:
        return {
            "researched": False,
            "notes": f"Research source failed: {exc}. Do not invent current facts.",
            "sources": [source],
        }
