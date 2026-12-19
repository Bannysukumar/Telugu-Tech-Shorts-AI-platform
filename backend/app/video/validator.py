import json
import subprocess
from pathlib import Path

from PIL import Image

from app.core.exceptions import AppError
from app.voice.processing import probe_duration


def write_contact_sheet(frames: list, output_path: Path, thumb_width: int = 180) -> Path:
    if not frames:
        raise AppError("No frames for contact sheet", status_code=500, code="no_contact_frames")
    thumbs = []
    for frame in frames:
        ratio = thumb_width / frame.width
        thumbs.append(frame.resize((thumb_width, max(1, int(frame.height * ratio)))))
    gap = 8
    width = gap + sum(t.width + gap for t in thumbs)
    height = max(t.height for t in thumbs) + gap * 2
    sheet = Image.new("RGB", (width, height), (8, 14, 32))
    x = gap
    for thumb in thumbs:
        sheet.paste(thumb, (x, gap))
        x += thumb.width + gap
    output_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(output_path, quality=88)
    return output_path


def _sample_frame_stats(video_path: Path, sample_count: int = 8) -> list[dict]:
    duration = probe_duration(video_path)
    if duration <= 0:
        return []
    stats = []
    for index in range(sample_count):
        ts = duration * (index + 0.5) / sample_count
        probe = subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-ss",
                f"{ts:.3f}",
                "-i",
                str(video_path),
                "-frames:v",
                "1",
                "-vf",
                "signalstats,metadata=print:file=-",
                "-f",
                "null",
                "-",
            ],
            capture_output=True,
            text=True,
            timeout=30,
        )
        blob = (probe.stdout or "") + (probe.stderr or "")
        yavg = None
        for token in blob.replace("\n", " ").split():
            if token.startswith("lavfi.signalstats.YAVG="):
                try:
                    yavg = float(token.split("=", 1)[1])
                except ValueError:
                    yavg = None
        stats.append({"t": round(ts, 3), "yavg": yavg, "ok": probe.returncode == 0})
    return stats


def validate_video(
    video_path: Path,
    *,
    expected_width: int,
    expected_height: int,
    min_duration: float,
    max_duration: float,
    require_visual_variance: bool = False,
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

    samples = _sample_frame_stats(video_path)
    yavgs = [s["yavg"] for s in samples if s.get("yavg") is not None]
    if require_visual_variance:
        if not yavgs:
            raise AppError("Could not sample frames for visual validation", status_code=500, code="visual_sample_failed")
        if all(v < 3.0 for v in yavgs):
            raise AppError("Video appears blank/black across sampled frames", status_code=500, code="blank_frames")
        if max(yavgs) - min(yavgs) < 0.5 and all(v < 8 for v in yavgs):
            raise AppError("Video lacks visible scene variance", status_code=500, code="static_blank")

    return {
        "duration": duration,
        "width": width,
        "height": height,
        "fps": video_stream.get("r_frame_rate"),
        "video_codec": video_stream.get("codec_name"),
        "audio_codec": audio_stream.get("codec_name"),
        "size_bytes": video_path.stat().st_size,
        "frame_samples": samples,
        "visual_ok": bool(yavgs) and not all(v < 3.0 for v in yavgs),
    }
