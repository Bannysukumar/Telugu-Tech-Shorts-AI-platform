import json
import subprocess
from pathlib import Path

from app.core.exceptions import AppError
from app.voice.processing import probe_duration


def validate_video(
    video_path: Path,
    *,
    expected_width: int,
    expected_height: int,
    min_duration: float,
    max_duration: float,
) -> dict:
    if not video_path.exists() or video_path.stat().st_size < 10_000:
        raise AppError("Rendered video file is missing or empty", status_code=500, code="video_missing")

    probe = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_streams",
            "-show_format",
            "-of",
            "json",
            str(video_path),
        ],
        capture_output=True,
        text=True,
        timeout=30,
    )
    if probe.returncode != 0:
        raise AppError("Video is not playable", status_code=500, code="video_unplayable")
    data = json.loads(probe.stdout or "{}")
    streams = data.get("streams") or []
    video_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)
    if not video_stream:
        raise AppError("Video stream missing", status_code=500, code="video_stream_missing")
    if not audio_stream:
        raise AppError("Audio stream missing", status_code=500, code="audio_stream_missing")
    width = int(video_stream.get("width") or 0)
    height = int(video_stream.get("height") or 0)
    if width != expected_width or height != expected_height:
        raise AppError(f"Unexpected resolution {width}x{height}", status_code=500, code="bad_resolution")
    duration = probe_duration(video_path)
    if duration < min_duration or duration > max_duration:
        raise AppError(f"Duration {duration:.2f}s is outside limits", status_code=500, code="bad_duration")

    frame_check = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(video_path),
            "-vf",
            "signalstats,metadata=print:file=-",
            "-frames:v",
            "3",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        text=True,
        timeout=60,
    )
    if frame_check.returncode != 0:
        raise AppError("Video contains unreadable frames", status_code=500, code="corrupt_frames")
    if "YAVG:0" in (frame_check.stdout + frame_check.stderr) and "YAVG=0" in (frame_check.stdout + frame_check.stderr):
        raise AppError("Video appears to contain empty frames", status_code=500, code="empty_frames")

    return {
        "duration": duration,
        "width": width,
        "height": height,
        "fps": video_stream.get("r_frame_rate"),
        "video_codec": video_stream.get("codec_name"),
        "audio_codec": audio_stream.get("codec_name"),
        "size_bytes": video_path.stat().st_size,
    }
