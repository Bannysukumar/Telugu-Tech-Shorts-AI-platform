import asyncio
from pathlib import Path

import edge_tts

from app.core.exceptions import AppError
from app.voice.base import VoiceProvider, VoiceResult
from app.voice.processing import normalize_audio, probe_duration


class EdgeTTSProvider(VoiceProvider):
    name = "edge"

    async def synthesize(
        self,
        text: str,
        output_path: Path,
        *,
        voice: str,
        rate: str,
        volume: str,
    ) -> VoiceResult:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        last_error: Exception | None = None
        for attempt in range(3):
            try:
                communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate, volume=volume)
                word_timings: list[dict] = []
                with output_path.open("wb") as handle:
                    async for chunk in communicate.stream():
                        if chunk["type"] == "audio":
                            handle.write(chunk["data"])
                        elif chunk["type"] == "WordBoundary":
                            word_timings.append(
                                {
                                    "text": chunk.get("text", ""),
                                    "offset": chunk.get("offset", 0) / 10_000_000,
                                    "duration": chunk.get("duration", 0) / 10_000_000,
                                }
                            )
                if not output_path.exists() or output_path.stat().st_size < 1000:
                    raise AppError("TTS produced an empty audio file", status_code=502, code="tts_empty")
                normalized = output_path.with_suffix(".norm.mp3")
                normalize_audio(output_path, normalized)
                normalized.replace(output_path)
                duration = probe_duration(output_path)
                return VoiceResult(
                    audio_path=output_path,
                    duration_seconds=duration,
                    provider=self.name,
                    voice=voice,
                    word_timings=word_timings,
                )
            except Exception as exc:
                last_error = exc
                await asyncio.sleep(1.5 * (attempt + 1))
        raise AppError(
            f"Edge TTS failed. This provider requires internet access and availability is not guaranteed. Error: {last_error}",
            status_code=502,
            code="tts_failed",
        )
