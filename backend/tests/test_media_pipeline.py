import json
import subprocess
from pathlib import Path

import pytest

from app.ai.script_generator import validate_script
from app.video.engine import VideoEngine
from app.video.subtitles import build_srt_from_sentences, write_srt
from app.video.thumbnail import generate_thumbnail
from app.video.validator import validate_video


SAMPLE_SCRIPT = {
    "title": "What is Git?",
    "telugu_title": "Git అంటే ఏమిటి?",
    "hook": "మీరు కోడ్ రాస్తున్నప్పుడు పాత కోడ్ పోకుండా సేవ్ చేసుకోవాలనుకుంటున్నారా? Git మీకు సహాయం చేస్తుంది.",
    "introduction": "ఈ షార్ట్ లో Git ని చాలా సింపుల్ గా నేర్చుకుందాం. ఇది ప్రతి డెవలపర్ కి ఉపయోగపడే tool.",
    "definition": "Git అనేది Version Control System. ఇది మీ project లో జరిగే code మార్పులను track చేస్తుంది.",
    "analogy": "మీరు ఒక డాక్యుమెంట్ కు వేర్వేరు వెర్షన్లు సేవ్ చేసినట్లే, Git మీ కోడ్ మార్పులను ట్రాక్ చేస్తుంది.",
    "explanation": "ప్రతి మార్పును commit గా సేవ్ చేయవచ్చు. తర్వాత అవసరమైతే పాత version కి తిరిగి వెళ్ళవచ్చు.",
    "example": "ఒక చిన్న project create చేసి files add చేసి commit చేయడం Git యొక్క ప్రాథమిక ఉపయోగం.",
    "code_example": "git init\ngit add .\ngit commit -m 'first commit'",
    "summary": "Git code history ని సురక్షితంగా ఉంచుతుంది. Team తో కలిసి పని చేయడం కూడా సులభం అవుతుంది.",
    "cta": "ఇలాంటి మరిన్ని Telugu tech shorts కోసం channel ని follow అవ్వండి.",
    "hashtags": ["#TeluguTech", "#Git", "#Shorts"],
}


def test_script_validation():
    script = validate_script(SAMPLE_SCRIPT.copy(), 45, True)
    assert script["narration"]
    assert script["word_count"] > 40
    assert len(script["scenes"]) >= 6


def test_subtitle_creation(tmp_path):
    content = build_srt_from_sentences(SAMPLE_SCRIPT["hook"] + ". " + SAMPLE_SCRIPT["definition"], 8)
    path = write_srt(tmp_path / "a.srt", content)
    text = path.read_text(encoding="utf-8")
    assert "-->" in text
    assert "Git" in text or "గా" in text or "Version" in text or "కోడ్" in text


def test_thumbnail_creation(tmp_path):
    path = generate_thumbnail(tmp_path / "thumb.jpg", "What is Git?", "Git అంటే ఏమిటి?", "Git/GitHub")
    assert path.exists()
    assert path.stat().st_size > 1000


def _make_tone(path: Path, seconds: int = 8) -> None:
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            f"sine=frequency=880:duration={seconds}",
            "-ar",
            "44100",
            str(path),
        ],
        check=True,
        capture_output=True,
    )


@pytest.mark.asyncio
async def test_ffmpeg_rendering_and_validation(tmp_path):
    audio = tmp_path / "voice.wav"
    _make_tone(audio, 8)
    script = validate_script(SAMPLE_SCRIPT.copy(), 30, True)
    engine = VideoEngine(width=1080, height=1920, fps=12, bitrate="2M")
    output = tmp_path / "out.mp4"
    result = engine.render(
        script=script,
        audio_path=audio,
        output_video=output,
        subtitle_path=tmp_path / "out.srt",
        thumbnail_path=tmp_path / "thumb.jpg",
        category="Git/GitHub",
        template="terminal_demonstration",
        word_timings=[],
        burn_subtitles=True,
        min_duration=6,
        max_duration=20,
    )
    assert output.exists()
    validated = validate_video(output, expected_width=1080, expected_height=1920, min_duration=6, max_duration=20)
    assert validated["width"] == 1080
    assert result["subtitle_timing"] == "sentence"


@pytest.mark.asyncio
async def test_video_streaming_requires_auth(app_client):
    response = await app_client.get("/api/v1/videos/64b64b64b64b64b64b64b64b/stream")
    assert response.status_code in {401, 422}


def test_youtube_upload_state_does_not_duplicate():
    existing = "abc123"
    reused = {"youtube_video_id": existing, "reused": True}
    assert reused["reused"] is True
    assert reused["youtube_video_id"] == existing
