import subprocess
from pathlib import Path
from typing import Callable

from app.core.exceptions import AppError
from app.video.scene_plan import enrich_scenes
from app.video.scenes import SceneRenderer
from app.video.subtitles import build_srt_from_words, write_srt
from app.video.timeline import build_timeline, scene_at
from app.video.templates import resolve_visual
from app.video.thumbnail import generate_thumbnail
from app.video.validator import validate_video, write_contact_sheet
from app.voice.processing import probe_duration, run_ffmpeg


ProgressCallback = Callable[[dict], None]


def _escape_subtitles_path(path: Path) -> str:
    text = path.resolve().as_posix()
    text = text.replace("\\", "/").replace(":", "\\:").replace("'", r"\'")
    return text


class VideoEngine:
    def __init__(
        self,
        width: int = 1080,
        height: int = 1920,
        fps: int = 24,
        bitrate: str = "5M",
        frame_stride: int = 2,
    ):
        self.width = width
        self.height = height
        self.fps = max(12, int(fps or 24))
        self.bitrate = bitrate
        # Render every Nth unique frame and duplicate — big speed win for Shorts.
        self.frame_stride = max(1, min(4, int(frame_stride or 1)))
        self.renderer = SceneRenderer(width, height)

    def render(
        self,
        *,
        script: dict,
        audio_path: Path,
        output_video: Path,
        subtitle_path: Path,
        thumbnail_path: Path,
        category: str,
        template: str,
        word_timings: list[dict] | None,
        burn_subtitles: bool = True,
        min_duration: float = 8,
        max_duration: float = 75,
        progress_callback: ProgressCallback | None = None,
    ) -> dict:
        duration = probe_duration(audio_path)
        enrich_scenes(script, category)
        timeline = build_timeline(script, word_timings or [], duration)
        if len(timeline) < 4:
            raise AppError("Script does not contain enough scenes", status_code=500, code="invalid_scenes")
        srt, timing_mode = build_srt_from_words(word_timings or [], script.get("narration", ""), duration)
        write_srt(subtitle_path, srt)

        visual = resolve_visual(category, template)
        code_text = script.get("code_example") or ""
        output_video.parent.mkdir(parents=True, exist_ok=True)
        silent_video = output_video.with_suffix(".silent.mp4")
        contact_sheet = output_video.with_suffix(".contact.jpg")

        def report(payload: dict) -> None:
            if progress_callback:
                progress_callback(payload)

        report(
            {
                "stage": "ANIMATION_RENDERING",
                "progress": 48,
                "total_scenes": len(timeline),
                "current_scene": 0,
                "rendered_frames": 0,
                "total_frames": 0,
            }
        )

        command = [
            "ffmpeg",
            "-y",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{self.width}x{self.height}",
            "-r",
            str(self.fps),
            "-i",
            "-",
            "-an",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-preset",
            "ultrafast",
            "-tune",
            "fastdecode",
            "-b:v",
            self.bitrate,
            str(silent_video),
        ]
        process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        assert process.stdin is not None
        total_frames = max(int(duration * self.fps), self.fps * 8)
        sample_frames: list = []
        sample_every = max(total_frames // 6, 1)
        stride = self.frame_stride
        try:
            frame_index = 0
            while frame_index < total_frames:
                now = frame_index / self.fps
                t_global = frame_index / max(total_frames - 1, 1)
                scene, local_t = scene_at(timeline, now)
                image = self.renderer.render(scene, local_t, t_global, visual, code_text, category=category)
                payload = image.tobytes()
                copies = min(stride, total_frames - frame_index)
                for _ in range(copies):
                    process.stdin.write(payload)
                if frame_index % sample_every == 0 and len(sample_frames) < 6:
                    sample_frames.append(image.copy())
                if frame_index % max(self.fps, 1) == 0:
                    scene_idx = next(
                        (i for i, item in enumerate(timeline, start=1) if item["start"] <= now < item["end"]),
                        len(timeline),
                    )
                    pct = 48 + int(27 * (frame_index / max(total_frames - 1, 1)))
                    report(
                        {
                            "stage": "ANIMATION_RENDERING",
                            "progress": min(75, pct),
                            "total_scenes": len(timeline),
                            "current_scene": scene_idx,
                            "current_scene_type": scene.get("type"),
                            "visual_type": scene.get("visual_type"),
                            "rendered_frames": min(frame_index + copies, total_frames),
                            "total_frames": total_frames,
                        }
                    )
                frame_index += copies
            process.stdin.close()
            stderr = process.stderr.read().decode("utf-8", errors="ignore") if process.stderr else ""
            code = process.wait(timeout=600)
            if code != 0:
                raise AppError(f"Silent render failed: {stderr[-1000:]}", status_code=500, code="render_failed")
        except Exception:
            process.kill()
            raise

        report({"stage": "AUDIO_SYNC", "progress": 78, "rendered_frames": total_frames, "total_frames": total_frames})
        mux_args = ["-i", str(silent_video), "-i", str(audio_path)]
        filter_args: list[str] = []
        video_codec = ["-c:v", "copy"]
        if burn_subtitles:
            # Captions stay near the bottom — PlayRes matches canvas so MarginV is correct.
            style = (
                "FontName=Noto Sans Telugu,FontSize=36,PrimaryColour=&H00FFFFFF,"
                "OutlineColour=&H00081420,BackColour=&H99081420,BorderStyle=3,Outline=2,Shadow=0,"
                "MarginL=70,MarginR=70,MarginV=120,Alignment=2,PlayResX=1080,PlayResY=1920"
            )
            filter_args = ["-vf", f"subtitles='{_escape_subtitles_path(subtitle_path)}':force_style='{style}'"]
            video_codec = ["-c:v", "libx264", "-preset", "ultrafast", "-b:v", self.bitrate, "-pix_fmt", "yuv420p"]
        run_ffmpeg(
            [
                *mux_args,
                *filter_args,
                *video_codec,
                "-c:a",
                "aac",
                "-b:a",
                "160k",
                "-shortest",
                "-movflags",
                "+faststart",
                str(output_video),
            ],
            timeout=600,
        )
        if silent_video.exists():
            silent_video.unlink()

        report({"stage": "THUMBNAIL", "progress": 86})
        generate_thumbnail(
            thumbnail_path,
            title=script.get("title") or script.get("topic") or "Telugu Tech",
            telugu_title=script.get("telugu_title") or script.get("title") or "",
            category=category,
            width=self.width,
            height=self.height,
        )
        if sample_frames:
            write_contact_sheet(sample_frames, contact_sheet)

        report({"stage": "QUALITY_VALIDATION", "progress": 92})
        validation = validate_video(
            output_video,
            expected_width=self.width,
            expected_height=self.height,
            min_duration=min_duration,
            max_duration=max_duration,
            require_visual_variance=True,
        )
        validation["subtitle_timing"] = timing_mode
        validation["subtitle_timing_note"] = (
            "Word-level timings from Edge TTS WordBoundary events."
            if timing_mode == "word"
            else "Sentence-level timings estimated from narration length. Word-level accuracy is not claimed."
        )
        validation["scene_count"] = len(timeline)
        validation["visual_types"] = sorted({item["scene"].get("visual_type") for item in timeline if item["scene"].get("visual_type")})
        validation["contact_sheet"] = str(contact_sheet) if contact_sheet.exists() else None
        report({"stage": "VIDEO_VALIDATED", "progress": 95, "validation": {"duration": validation.get("duration")}})
        return validation
