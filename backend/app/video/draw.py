from PIL import Image, ImageDraw

from app.video.fonts import latin_font_path, load_font, telugu_font_path
from app.video.theme import Theme


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * max(0.0, min(1.0, t))


def ease_out(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def new_canvas(width: int, height: int, theme: Theme) -> Image.Image:
    image = Image.new("RGB", (width, height), theme.background)
    draw = ImageDraw.Draw(image, "RGBA")
    for y in range(height):
        mix = y / max(height - 1, 1)
        color = tuple(int(lerp(theme.background[i], theme.background_alt[i], mix)) for i in range(3))
        draw.line([(0, y), (width, y)], fill=color)
    return image


def draw_grid(image: Image.Image, theme: Theme, offset: int = 0) -> None:
    draw = ImageDraw.Draw(image, "RGBA")
    w, h = image.size
    spacing = 72
    color = (*theme.accent_two, 28)
    for x in range(-spacing, w + spacing, spacing):
        draw.line([(x + offset % spacing, 0), (x + offset % spacing, h)], fill=color, width=1)
    for y in range(-spacing, h + spacing, spacing):
        draw.line([(0, y + (offset // 2) % spacing), (w, y + (offset // 2) % spacing)], fill=color, width=1)


def rounded_rect(draw: ImageDraw.ImageDraw, box, radius: int, fill, outline=None, width: int = 2) -> None:
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def _is_telugu(ch: str) -> bool:
    return "\u0c00" <= ch <= "\u0c7f"


def split_runs(text: str) -> list[tuple[str, str]]:
    runs: list[tuple[str, str]] = []
    if not text:
        return runs
    mode = "te" if _is_telugu(text[0]) else "la"
    buf = text[0]
    for ch in text[1:]:
        if ch.isspace():
            buf += ch
            continue
        next_mode = "te" if _is_telugu(ch) else "la"
        if next_mode == mode:
            buf += ch
        else:
            runs.append((mode, buf))
            mode = next_mode
            buf = ch
    runs.append((mode, buf))
    return runs


def run_font(mode: str, size: int, bold: bool = False):
    path = telugu_font_path(bold) if mode == "te" else latin_font_path(bold)
    return load_font(path, size)


def measure_mixed(draw: ImageDraw.ImageDraw, text: str, size: int, bold: bool = False) -> tuple[int, int]:
    width = 0
    height = size
    for mode, run in split_runs(text):
        font = run_font(mode, size, bold)
        bbox = draw.textbbox((0, 0), run, font=font)
        width += bbox[2] - bbox[0]
        height = max(height, bbox[3] - bbox[1])
    return width, height


def draw_mixed(draw: ImageDraw.ImageDraw, text: str, x: float, y: float, size: int, fill, bold: bool = False) -> int:
    cursor = x
    height = size
    for mode, run in split_runs(text):
        font = run_font(mode, size, bold)
        draw.text((cursor, y), run, font=font, fill=fill)
        bbox = draw.textbbox((0, 0), run, font=font)
        cursor += bbox[2] - bbox[0]
        height = max(height, bbox[3] - bbox[1])
    return height


def wrap_text(text: str, font, max_width: int, draw: ImageDraw.ImageDraw, bold: bool = False) -> list[str]:
    size = int(getattr(font, "size", 36) or 36)
    words = (text or "").replace("\n", " \n ").split()
    lines: list[str] = []
    current = ""
    for word in words:
        if word == "\n":
            if current:
                lines.append(current)
            current = ""
            continue
        trial = word if not current else f"{current} {word}"
        width, _ = measure_mixed(draw, trial, size, bold)
        if width <= max_width:
            current = trial
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines or [""]


def _font_bold(font) -> bool:
    path = str(getattr(font, "path", "") or "")
    return "Bold" in path or "bold" in path


def draw_centered_text(draw, text, y, font, fill, width, max_width=None, bold: bool | None = None) -> int:
    size = int(getattr(font, "size", 36) or 36)
    bold = _font_bold(font) if bold is None else bold
    lines = wrap_text(text, font, max_width or int(width * 0.84), draw, bold=bold)
    for line in lines:
        tw, th = measure_mixed(draw, line, size, bold)
        draw_mixed(draw, line, (width - tw) / 2, y, size, fill, bold=bold)
        y += th + 12
    return y


def pick_font(text: str, size: int, bold: bool = False):
    if any(_is_telugu(ch) for ch in text or "") and not any(ch.isascii() and ch.isalnum() for ch in text or ""):
        return load_font(telugu_font_path(bold), size)
    if any(_is_telugu(ch) for ch in text or ""):
        return load_font(latin_font_path(bold), size)
    return load_font(latin_font_path(bold), size)


def draw_progress(draw, x, y, w, h, progress, theme: Theme) -> None:
    rounded_rect(draw, (x, y, x + w, y + h), 10, (*theme.card, 255))
    fill_w = int(w * max(0.0, min(1.0, progress)))
    if fill_w > 8:
        rounded_rect(draw, (x, y, x + fill_w, y + h), 10, (*theme.accent, 255))
