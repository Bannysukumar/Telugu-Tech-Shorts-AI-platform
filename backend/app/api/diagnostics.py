import subprocess
from pathlib import Path

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse

from app.api.deps import require_admin
from app.ai.script_generator import validate_script
from app.services.diagnostics_service import DiagnosticsService
from app.utils.files import storage_root
from app.video.engine import VideoEngine

router = APIRouter(prefix="/diagnostics", tags=["diagnostics"])


@router.get("/rendering")
async def rendering_diagnostics(_user=Depends(require_admin)):
    return await DiagnosticsService().run()


@router.post("/rendering/sample")
async def render_sample_video(_user=Depends(require_admin)):
    """Render a short sample with real visuals for diagnostics."""
    sample = {
        "title": "What is an API?",
        "telugu_title": "API అంటే ఏమిటి?",
        "hook": "యాప్ ఎలా సమాధానం తెచ్చుకుంటుంది?",
        "introduction": "ఈ షార్ట్ లో API ని సింపుల్ గా చూద్దాం.",
        "definition": "API అనేది రెండు సిస్టమ్స్ మధ్య bridge.",
        "analogy": "రెస్టారెంట్ waiter లాగా request తీసుకెళ్తుంది.",
        "explanation": "యాప్ request పంపితే server response ఇస్తుంది.",
        "example": "వాతావరణ యాప్ city పంపి temperature తీసుకుంటుంది.",
        "code_example": "GET /weather?city=Hyd\n{ \"temp\": 31 }",
        "summary": "API apps కి data సులభం చేస్తుంది.",
        "cta": "మరిన్ని Telugu tech shorts కోసం follow అవ్వండి.",
        "hashtags": ["#TeluguTech", "#API", "#Shorts"],
    }
    script = validate_script(sample, 30, True)
    out_dir = storage_root() / "diagnostics"
    out_dir.mkdir(parents=True, exist_ok=True)
    audio = out_dir / "sample_tone.wav"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "lavfi", "-i", "sine=frequency=720:duration=8", "-ar", "44100", str(audio)],
        check=True,
        capture_output=True,
    )
    engine = VideoEngine(width=1080, height=1920, fps=12, bitrate="2M")
    output = out_dir / "sample_api.mp4"
    validation = engine.render(
        script=script,
        audio_path=audio,
        output_video=output,
        subtitle_path=out_dir / "sample_api.srt",
        thumbnail_path=out_dir / "sample_api.jpg",
        category="Web development",
        template="architecture_diagram",
        word_timings=[],
        burn_subtitles=True,
        min_duration=6,
        max_duration=20,
    )
    return {
        "ok": True,
        "output": str(output),
        "stream_url": "/api/v1/diagnostics/rendering/sample/stream",
        "validation": validation,
        "visual_types": validation.get("visual_types"),
    }


@router.get("/rendering/sample/stream")
async def stream_sample(_user=Depends(require_admin)):
    path = storage_root() / "diagnostics" / "sample_api.mp4"
    if not path.exists():
        from app.core.exceptions import NotFoundError

        raise NotFoundError("Sample video not rendered yet")
    return FileResponse(path, media_type="video/mp4", filename="sample_api.mp4")
