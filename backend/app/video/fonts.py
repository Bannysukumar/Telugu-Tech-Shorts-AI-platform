from pathlib import Path

from PIL import ImageFont

FONT_DIR = Path(__file__).resolve().parent / "fonts"


def _first_existing(candidates: list[Path]) -> Path | None:
    for path in candidates:
        if path.exists():
            return path
    return None


def telugu_font_path(bold: bool = False) -> Path:
    names = ["NotoSansTelugu-Bold.ttf", "NotoSansTelugu-Regular.ttf"] if bold else ["NotoSansTelugu-Regular.ttf", "NotoSansTelugu-Bold.ttf"]
    found = _first_existing([FONT_DIR / name for name in names])
    if found:
        return found
    system = _first_existing(
        [
            Path("/usr/share/fonts/truetype/noto/NotoSansTelugu-Regular.ttf"),
            Path("/usr/share/fonts/truetype/noto/NotoSansTelugu-Bold.ttf"),
            Path("C:/Windows/Fonts/Nirmala.ttc"),
        ]
    )
    if not system:
        raise FileNotFoundError("Telugu font not found. Install Noto Sans Telugu.")
    return system


def latin_font_path(bold: bool = False) -> Path:
    names = ["NotoSans-Bold.ttf", "NotoSans-Regular.ttf"] if bold else ["NotoSans-Regular.ttf", "NotoSans-Bold.ttf"]
    found = _first_existing([FONT_DIR / name for name in names])
    if found:
        return found
    system = _first_existing(
        [
            Path("/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf"),
            Path("C:/Windows/Fonts/segoeui.ttf"),
            Path("C:/Windows/Fonts/arial.ttf"),
        ]
    )
    return system or telugu_font_path(bold)


def mono_font_path() -> Path:
    found = _first_existing(
        [
            FONT_DIR / "JetBrainsMono-Regular.ttf",
            Path("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"),
            Path("C:/Windows/Fonts/consola.ttf"),
        ]
    )
    return found or latin_font_path()


def load_font(path: Path, size: int) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype(str(path), size=size, layout_engine=ImageFont.Layout.RAQM)
    except Exception:
        return ImageFont.truetype(str(path), size=size)
