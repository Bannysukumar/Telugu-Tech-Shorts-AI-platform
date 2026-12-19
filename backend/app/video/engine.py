import subprocess
from pathlib import Path

from app.core.exceptions import AppError
from app.video.scenes import SceneRenderer
from app.video.subtitles import build_srt_from_words, write_srt
from app.video.templates import resolve_visual
from app.video.thumbnail import generate_thumbnail
from app.video.validator import validate_video
from app.voice.processing import probe_duration, run_ffmpeg


def _escape_subtitles_path(path: Path) -> str:
    text = path.resolve().as_posix()
    text = text.replace("\\", "/").replace(":", "\\:").replace("'", r"\'")
    return text


class VideoEngine:
    def __init__(self, width: int = 1080, height: int = 1920, fps: int = 30, bitrate: str = "6M"):
        self.width = width
        self.height = height
        self.fps = fps
        self.bitrate = bitrate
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
    ) -> dict:
        duration = probe_duration(audio_path)
        scenes = script.get("scenes") or []
        if len(scenes) < 4:
            raise AppError("Script does not contain enough scenes", status_code=500, code="invalid_scenes")
        srt, timing_mode = build_srt_from_words(word_timings or [], script.get("narration", ""), duration)
        write_srt(subtitle_path, srt)

        visual = resolve_visual(category, template)
        code_text = script.get("code_example") or ""
        output_video.parent.mkdir(parents=True, exist_ok=True)
        silent_video = output_video.with_suffix(".silent.mp4")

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
            "veryfast",
            "-b:v",
            self.bitrate,
            str(silent_video),
        ]
        process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        assert process.stdin is not None
        total_frames = max(int(duration * self.fps), self.fps * 8)
        scene_count = len(scenes)
        try:
            for frame_index in range(total_frames):
                t_global = frame_index / max(total_frames - 1, 1)
                scene_pos = t_global * scene_count
                scene_index = min(int(scene_pos), scene_count - 1)
                local_t = scene_pos - scene_index
                image = self.renderer.render(scenes[scene_index], local_t, t_global, visual, code_text)
                process.stdin.write(image.tobytes())
            process.stdin.close()
            stderr = process.stderr.read().decode("utf-8", errors="ignore") if process.stderr else ""
            code = process.wait(timeout=600)
            if code != 0:
                raise AppError(f"Silent render failed: {stderr[-1000:]}", status_code=500, code="render_failed")
        except Exception:
            process.kill()
            raise

        mux_args = ["-i", str(silent_video), "-i", str(audio_path)]
        filter_args: list[str] = []
        if burn_subtitles:
            style = "FontName=Noto Sans Telugu,FontSize=18,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=3,Outline=2,Shadow=0,MarginV=140,Alignment=2"
            filter_args = ["-vf", f"subtitles='{_escape_subtitles_path(subtitle_path)}':force_style='{style}'"]
        run_ffmpeg(
            [
                *mux_args,
                *filter_args,
                "-c:v",
                "libx264",
                "-c:a",
                "aac",
                "-b:a",
                "160k",
                "-shortest",
                "-movflags",
                "+faststart",
                "-pix_fmt",
                "yuv420p",
                str(output_video),
            ],
            timeout=600,
        )
        if silent_video.exists():
            silent_video.unlink()

        generate_thumbnail(
            thumbnail_path,
            title=script.get("title") or script.get("topic") or "Telugu Tech",
            telugu_title=script.get("telugu_title") or script.get("title") or "",
            category=category,
            width=self.width,
            height=self.height,
        )
        validation = validate_video(
            output_video,
            expected_width=self.width,
            expected_height=self.height,
            min_duration=min_duration,
            max_duration=max_duration,
        )
        validation["subtitle_timing"] = timing_mode
        validation["subtitle_timing_note"] = (
            "Word-level timings from Edge TTS WordBoundary events."
            if timing_mode == "word"
            else "Sentence-level timings estimated from narration length. Word-level accuracy is not claimed."
        )
        return validation
