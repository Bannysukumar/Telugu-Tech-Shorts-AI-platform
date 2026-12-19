import json
from typing import Any, Optional

import httpx

from app.core.exceptions import AppError
from app.services.settings_service import SettingsService


class OllamaClient:
    def __init__(self, base_url: Optional[str] = None, model: Optional[str] = None, timeout: Optional[int] = None):
        self._base_url = base_url
        self._model = model
        self._timeout = timeout

    async def _config(self) -> tuple[str, str, int, float]:
        from app.core.config import get_settings

        runtime = get_settings()
        base_url = self._base_url or runtime.ollama_base_url
        model = self._model or runtime.ollama_model
        timeout = int(self._timeout or runtime.ollama_timeout_seconds or 120)
        temperature = float(runtime.ollama_temperature or 0.4)
        try:
            settings = SettingsService()
            base_url = self._base_url or await settings.get_value("ollama_base_url") or base_url
            model = self._model or await settings.get_value("ollama_model") or model
            timeout = int(self._timeout or await settings.get_value("ollama_timeout_seconds") or timeout)
            temperature = float(await settings.get_value("ollama_temperature") or temperature)
        except Exception:
            pass
        return str(base_url).rstrip("/"), str(model), timeout, temperature

    async def health(self) -> dict[str, Any]:
        base_url, model, timeout, _ = await self._config()
        try:
            async with httpx.AsyncClient(timeout=min(timeout, 10)) as client:
                response = await client.get(f"{base_url}/api/tags")
                response.raise_for_status()
                models = [item.get("name") for item in response.json().get("models", [])]
                return {"ok": True, "models": models, "configured_model": model, "url": base_url}
        except Exception as exc:
            return {"ok": False, "error": str(exc), "configured_model": model, "url": base_url}

    async def generate_json(self, prompt: str, system: str) -> dict[str, Any]:
        base_url, model, timeout, temperature = await self._config()
        payload = {
            "model": model,
            "stream": False,
            "format": "json",
            "options": {"temperature": temperature, "num_predict": 2800},
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
        }
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.post(f"{base_url}/api/chat", json=payload)
                response.raise_for_status()
                content = response.json().get("message", {}).get("content", "")
        except Exception as exc:
            raise AppError(f"Ollama request failed: {exc!r}", status_code=502, code="ollama_unavailable") from exc
        return _parse_json_content(content)


def _parse_json_content(content: str) -> dict[str, Any]:
    text = (content or "").strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
        text = text.strip()
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        start = text.find("{")
        end = text.rfind("}")
        if start >= 0 and end > start:
            data = json.loads(text[start : end + 1])
        else:
            raise AppError("Ollama returned malformed JSON", status_code=502, code="invalid_ai_json") from exc
    if not isinstance(data, dict):
        raise AppError("Ollama JSON root must be an object", status_code=502, code="invalid_ai_json")
    return data
