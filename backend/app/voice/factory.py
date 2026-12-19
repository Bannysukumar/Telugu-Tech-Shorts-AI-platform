from app.core.exceptions import AppError
from app.services.settings_service import SettingsService
from app.voice.base import VoiceProvider
from app.voice.edge_tts_provider import EdgeTTSProvider

_PROVIDERS: dict[str, type[VoiceProvider]] = {
    "edge": EdgeTTSProvider,
}


def register_provider(name: str, provider_cls: type[VoiceProvider]) -> None:
    _PROVIDERS[name] = provider_cls


async def get_voice_provider() -> tuple[VoiceProvider, dict]:
    settings = SettingsService()
    provider_name = str(await settings.get_value("tts_provider", "edge"))
    voice = str(await settings.get_value("tts_voice", "te-IN-ShrutiNeural"))
    rate = str(await settings.get_value("tts_rate", "+0%"))
    volume = str(await settings.get_value("tts_volume", "+0%"))
    provider_cls = _PROVIDERS.get(provider_name)
    if not provider_cls:
        raise AppError(f"Unknown voice provider '{provider_name}'", status_code=400, code="unknown_tts_provider")
    return provider_cls(), {"voice": voice, "rate": rate, "volume": volume, "provider": provider_name}
