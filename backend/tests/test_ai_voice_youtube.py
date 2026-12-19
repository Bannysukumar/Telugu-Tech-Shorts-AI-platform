from pathlib import Path

import pytest

from app.ai.script_generator import ScriptGenerator
from app.voice.edge_tts_provider import EdgeTTSProvider
from app.youtube.client import YouTubeServiceClient


class FakeOllama:
    async def generate_json(self, prompt: str, system: str):
        return {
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
            "hashtags": ["#TeluguTech", "#Git"],
        }


@pytest.mark.asyncio
async def test_script_generation_with_mock():
    generator = ScriptGenerator(client=FakeOllama())
    script = await generator.generate(
        topic="What is Git?",
        category="Git/GitHub",
        difficulty="beginner",
        duration_seconds=45,
        include_code=True,
    )
    assert "Git" in script["definition"]
    assert script["research"]["researched"] is False


@pytest.mark.asyncio
async def test_voice_generation_mocked(monkeypatch, tmp_path):
    async def fake_synth(self, text, output_path, voice, rate, volume):
        output_path.write_bytes(b"ID3" + b"0" * 2000)
        from app.voice.base import VoiceResult

        return VoiceResult(output_path, 8.0, "edge", voice, [])

    monkeypatch.setattr(EdgeTTSProvider, "synthesize", fake_synth)
    provider = EdgeTTSProvider()
    result = await provider.synthesize("నమస్కారం", tmp_path / "a.mp3", voice="te-IN-ShrutiNeural", rate="+0%", volume="+0%")
    assert result.voice == "te-IN-ShrutiNeural"


@pytest.mark.asyncio
async def test_youtube_status_without_credentials(auth_client):
    response = await auth_client.get("/api/v1/youtube/status")
    assert response.status_code == 200
    assert response.json()["connected"] is False


@pytest.mark.asyncio
async def test_youtube_upload_reuses_existing_id():
    client = YouTubeServiceClient()
    result = await client.upload_video(
        file_path="missing.mp4",
        title="t",
        description="d",
        tags=[],
        privacy="private",
        existing_video_id="already-uploaded",
    )
    assert result["reused"] is True
    assert result["youtube_video_id"] == "already-uploaded"
