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


def wrap_text(text: str, font, max_width: int, draw: ImageDraw.ImageDraw) -> list[str]:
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
        bbox = draw.textbbox((0, 0), trial, font=font)
        if bbox[2] - bbox[0] <= max_width:
            current = trial
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines or [""]


def draw_centered_text(draw, text, y, font, fill, width, max_width=None) -> int:
    lines = wrap_text(text, font, max_width or int(width * 0.84), draw)
    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=font)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        draw.text(((width - tw) / 2, y), line, font=font, fill=fill)
        y += th + 12
    return y


def pick_font(text: str, size: int, bold: bool = False):
    if any("\u0c00" <= ch <= "\u0c7f" for ch in text or ""):
        return load_font(telugu_font_path(bold), size)
    return load_font(latin_font_path(bold), size)


def draw_progress(draw, x, y, w, h, progress, theme: Theme) -> None:
    rounded_rect(draw, (x, y, x + w, y + h), 10, (*theme.card, 255))
    fill_w = int(w * max(0.0, min(1.0, progress)))
    if fill_w > 8:
        rounded_rect(draw, (x, y, x + fill_w, y + h), 10, (*theme.accent, 255))
