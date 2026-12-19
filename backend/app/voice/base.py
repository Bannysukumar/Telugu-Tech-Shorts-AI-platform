from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path


@dataclass
class VoiceResult:
    audio_path: Path
    duration_seconds: float
    provider: str
    voice: str
    word_timings: list[dict]


class VoiceProvider(ABC):
    name: str

    @abstractmethod
    async def synthesize(
        self,
        text: str,
        output_path: Path,
        *,
        voice: str,
        rate: str,
        volume: str,
    ) -> VoiceResult:
        raise NotImplementedError
