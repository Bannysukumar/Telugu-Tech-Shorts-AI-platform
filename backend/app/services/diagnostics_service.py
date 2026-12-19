from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from app.core.config import get_settings
from app.database.mongo import get_database
from app.utils.serialization import serialize_document
from app.utils.time import utcnow
from app.video.fonts import load_font, mono_font_path, telugu_font_path
from app.voice.factory import get_voice_provider


class DiagnosticsService:
    def __init__(self):
        self.db = get_database()
        self.settings = get_settings()

    async def run(self) -> dict:
        results = {
            "checked_at": utcnow().isoformat(),
            "ffmpeg": self._tool_version("ffmpeg"),
            "ffprobe": self._tool_version("ffprobe"),
            "telugu_font": self._font_status(),
            "mono_font": {"path": str(mono_font_path()), "exists": Path(mono_font_path()).exists()},
            "tts": await self._tts_status(),
            "storage": self._storage_status(),
            "browser_renderer": {
                "status": "not_required",
                "note": "Current engine uses Pillow + FFmpeg. Playwright HTML renderer is optional and not enabled.",
            },
            "last_jobs": await self._last_jobs(),
            "recent_errors": await self._recent_errors(),
        }
        results["healthy"] = all(
            [
                results["ffmpeg"]["ok"],
                results["ffprobe"]["ok"],
                results["telugu_font"]["ok"],
                results["storage"]["ok"],
            ]
        )
        await self.db.rendering_diagnostics.insert_one({**results, "created_at": utcnow()})
        return results

    def _tool_version(self, name: str) -> dict:
        path = shutil.which(name)
        if not path:
            return {"ok": False, "path": None, "version": None, "error": f"{name} not found on PATH"}
        try:
            proc = subprocess.run([name, "-version"], capture_output=True, text=True, timeout=10)
            line = (proc.stdout or proc.stderr or "").splitlines()[0] if proc.returncode == 0 else ""
            return {"ok": proc.returncode == 0, "path": path, "version": line, "error": None if proc.returncode == 0 else proc.stderr[-300:]}
        except Exception as exc:
            return {"ok": False, "path": path, "version": None, "error": str(exc)}

    def _font_status(self) -> dict:
        path = Path(telugu_font_path())
        ok = False
        error = None
        try:
            font = load_font(path, 32)
            ok = font is not None and path.exists()
        except Exception as exc:
            error = str(exc)
        return {"ok": ok, "path": str(path), "exists": path.exists(), "error": error}

    async def _tts_status(self) -> dict:
        try:
            provider, cfg = await get_voice_provider()
            return {"ok": True, "provider": getattr(provider, "name", type(provider).__name__), "voice": cfg.get("voice")}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    def _storage_status(self) -> dict:
        root = Path(self.settings.storage_root).resolve()
        try:
            root.mkdir(parents=True, exist_ok=True)
            probe = root / ".write_test"
            probe.write_text("ok", encoding="utf-8")
            probe.unlink(missing_ok=True)
            return {"ok": True, "path": str(root)}
        except Exception as exc:
            return {"ok": False, "path": str(root), "error": str(exc)}

    async def _last_jobs(self) -> list[dict]:
        items = await self.db.jobs.find({}).sort("created_at", -1).limit(8).to_list(length=8)
        return [serialize_document(item) for item in items]

    async def _recent_errors(self) -> list[dict]:
        items = (
            await self.db.videos.find({"generation_status": "failed"})
            .sort("updated_at", -1)
            .limit(8)
            .to_list(length=8)
        )
        return [
            {
                "id": str(item["_id"]),
                "title": item.get("title"),
                "error_message": item.get("error_message"),
                "updated_at": item.get("updated_at").isoformat() if item.get("updated_at") else None,
            }
            for item in items
        ]
