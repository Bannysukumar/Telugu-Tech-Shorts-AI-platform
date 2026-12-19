from pathlib import Path

import pytest
from PIL import Image

from app.ai.script_generator import validate_script
from app.video.engine import VideoEngine
from app.video.scene_plan import enrich_scenes
from app.video.scenes import SceneRenderer
from app.video.visualizers.dispatch import resolve_visual_type


SAMPLES = [
    ("Programming", "coding_demonstration", "for i in range(3):\n    print(i)", "Python loop"),
    ("Git/GitHub", "terminal_demonstration", "git init\ngit add .\ngit commit -m 'x'", "Git commit"),
    ("Blockchain", "concept_animation", "", "Blockchain transaction"),
    ("Artificial intelligence", "concept_animation", "", "Neural network"),
    ("Web development", "architecture_diagram", "GET /weather\n{\"temp\":31}", "API request"),
]


def _base_script(title: str, code: str) -> dict:
    return {
        "title": title,
        "telugu_title": f"{title} అంటే ఏమిటి?",
        "hook": f"{title} గురించి beginners ఎందుకు confuse అవుతారో తెలుసా?",
        "introduction": f"ఈ షార్ట్ లో {title} ని చాలా సింపుల్ గా Telugu లో నేర్చుకుందాం.",
        "definition": f"{title} అనేది developers ప్రతిరోజు వాడే ఒక ముఖ్యమైన technology idea.",
        "analogy": "రోజువారీ జీవితం లో waiter లాగా ఒక మధ్యవర్తి పని చేసినట్టు ఇది కూడా పని చేస్తుంది.",
        "explanation": "ముందు input వస్తుంది, తర్వాత processing జరుగుతుంది, చివరికి clear output వస్తుంది.",
        "example": "ఒక చిన్న practical example తో ఈ flow ని step by step గా చూద్దాం.",
        "code_example": code,
        "summary": "ఇప్పుడు ఈ concept మీకు clear అయి ఉండాలి, practice చేస్తే మరింత బాగా అలవాటవుతుంది.",
        "cta": "ఇలాంటి మరిన్ని Telugu tech shorts కోసం channel ని follow అవ్వండి.",
        "hashtags": ["#TeluguTech", "#Shorts"],
    }


def test_visual_type_resolution():
    assert resolve_visual_type("Programming", "code", "Python loop", "") == "programming"
    assert resolve_visual_type("Git/GitHub", "example", "commit", "") == "git"
    assert resolve_visual_type("Blockchain", "diagram", "", "") == "blockchain"
    assert resolve_visual_type("Artificial intelligence", "intro", "", "") == "ai"
    assert resolve_visual_type("Web development", "example", "API", "") == "web"


def test_scene_frames_are_not_blank(tmp_path: Path):
    renderer = SceneRenderer(540, 960)
    for category, _template, code, title in SAMPLES:
        script = validate_script(_base_script(title, code), 30, True)
        scenes = enrich_scenes(script, category)
        assert scenes
        for scene in scenes[:4]:
            frame = renderer.render(scene, 0.55, 0.4, "code", code, category=category)
            assert frame.size == (540, 960)
            # Non-black pixel check: average luminance should be above near-black.
            gray = frame.convert("L")
            avg = sum(gray.getdata()) / (gray.width * gray.height)
            assert avg > 12, f"{category}/{scene.get('type')} looked blank (avg={avg})"
            safe = category.replace("/", "_").replace(" ", "_")
            out = tmp_path / f"{safe}_{scene.get('type')}.jpg"
            frame.save(out, quality=85)
            assert out.stat().st_size > 2000


def _make_tone(path: Path, seconds: int = 8) -> None:
    import subprocess

    subprocess.run(
        ["ffmpeg", "-y", "-f", "lavfi", "-i", f"sine=frequency=880:duration={seconds}", "-ar", "44100", str(path)],
        check=True,
        capture_output=True,
    )


@pytest.mark.asyncio
async def test_sample_mp4s_have_visual_variance(tmp_path: Path):
    audio = tmp_path / "tone.wav"
    _make_tone(audio, 8)
    engine = VideoEngine(width=540, height=960, fps=8, bitrate="1M")
    for category, template, code, title in SAMPLES:
        script = validate_script(_base_script(title, code), 30, True)
        output = tmp_path / f"{category.replace('/', '_')}.mp4"
        result = engine.render(
            script=script,
            audio_path=audio,
            output_video=output,
            subtitle_path=tmp_path / f"{category}.srt",
            thumbnail_path=tmp_path / f"{category}.jpg",
            category=category,
            template=template,
            word_timings=[],
            burn_subtitles=False,
            min_duration=6,
            max_duration=20,
        )
        assert output.exists()
        assert output.stat().st_size > 20_000
        assert result.get("visual_ok") is True
        assert result.get("scene_count", 0) >= 4
        assert result.get("visual_types")
        contact = Path(str(result.get("contact_sheet") or ""))
        assert contact.exists()
        assert contact.stat().st_size > 1000
