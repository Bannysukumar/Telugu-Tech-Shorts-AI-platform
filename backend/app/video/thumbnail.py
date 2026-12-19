from pathlib import Path

from PIL import ImageDraw

from app.video.draw import draw_centered_text, draw_grid, draw_mixed, new_canvas, pick_font, rounded_rect
from app.video.theme import get_theme


def generate_thumbnail(path: Path, title: str, telugu_title: str, category: str, width: int = 1080, height: int = 1920) -> Path:
    theme = get_theme()
    image = new_canvas(width, height, theme)
    draw_grid(image, theme, offset=24)
    draw = ImageDraw.Draw(image, "RGBA")
    draw.rectangle((0, 0, width, 22), fill=theme.accent)
    draw_mixed(draw, "TELUGU TECH SHORTS", 80, 70, 30, theme.accent_two, bold=True)
    rounded_rect(draw, (70, 180, width - 70, 520), 36, (*theme.card, 240), (*theme.accent_two, 220), 4)
    draw_centered_text(draw, category.upper(), 230, pick_font(category, 32, bold=True), theme.accent_two, width)
    draw_centered_text(draw, telugu_title or title, 310, pick_font(telugu_title or title, 58, bold=True), theme.text, width, width - 180, bold=True)
    draw_centered_text(draw, title, 430, pick_font(title, 34), theme.highlight, width, width - 200)

    rounded_rect(draw, (150, 640, 400, 1060), 36, (10, 18, 36, 255), (*theme.accent_two, 230), 4)
    rounded_rect(draw, (174, 690, 376, 980), 18, (*theme.card, 255))
    draw_mixed(draw, "Weather", 196, 760, 28, theme.accent_two, bold=True)
    draw_mixed(draw, "31 C", 214, 840, 36, theme.highlight, bold=True)
    draw.line((430, 840, 640, 840), fill=theme.highlight, width=8)
    draw.polygon([(640, 840), (612, 822), (612, 858)], fill=theme.highlight)
    draw.ellipse((680, 760, 860, 900), fill=theme.accent)
    draw.ellipse((760, 700, 980, 880), fill=theme.accent_two)
    draw.ellipse((840, 760, 1020, 910), fill=theme.accent)
    draw_mixed(draw, "API", 820, 790, 36, theme.background, bold=True)

    rounded_rect(draw, (70, 1180, width - 70, 1560), 32, (*theme.background_alt, 240), (*theme.highlight, 220), 4)
    draw_centered_text(draw, "యాప్  →  API  →  సమాధానం", 1260, pick_font("యాప్", 36, bold=True), theme.text, width, bold=True)
    draw_centered_text(draw, "నిజమైన ఉదాహరణతో", 1380, pick_font("ఉదాహరణ", 34), theme.muted, width)
    draw_centered_text(draw, "Learn in Telugu", 1660, pick_font("Learn", 40, bold=True), theme.accent, width, bold=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path, format="JPEG", quality=92)
    return path
