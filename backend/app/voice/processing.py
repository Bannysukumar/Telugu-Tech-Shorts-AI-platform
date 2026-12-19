import json
import subprocess
from pathlib import Path

from app.core.exceptions import AppError


def run_ffmpeg(args: list[str], timeout: int = 300) -> subprocess.CompletedProcess:
    command = ["ffmpeg", "-y", *args]
    result = subprocess.run(command, capture_output=True, text=True, timeout=timeout)
    if result.returncode != 0:
        raise AppError(f"FFmpeg failed: {result.stderr[-1200:]}", status_code=500, code="ffmpeg_failed")
    return result


def probe_duration(path: Path) -> float:
    result = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "json",
            str(path),
        ],
        capture_output=True,
        text=True,
        timeout=30,
    )
    if result.returncode != 0:
        raise AppError("Unable to probe media duration", status_code=500, code="ffprobe_failed")
    data = json.loads(result.stdout or "{}")
    duration = float(data.get("format", {}).get("duration") or 0)
    if duration <= 0:
        raise AppError("Media duration is invalid", status_code=500, code="invalid_duration")
    return duration


def normalize_audio(source: Path, destination: Path) -> None:
    run_ffmpeg(
        [
            "-i",
            str(source),
            "-af",
            "loudnorm=I=-16:TP=-1.5:LRA=11",
            "-ar",
            "44100",
            "-ac",
            "1",
            str(destination),
        ],
        timeout=120,
    )
