from pathlib import Path

from PIL import ImageDraw

from app.video.draw import draw_centered_text, draw_grid, new_canvas, pick_font, rounded_rect
from app.video.theme import get_theme


def generate_thumbnail(path: Path, title: str, telugu_title: str, category: str, width: int = 1080, height: int = 1920) -> Path:
    theme = get_theme()
    image = new_canvas(width, height, theme)
    draw_grid(image, theme, offset=24)
    draw = ImageDraw.Draw(image, "RGBA")
    draw.rectangle((0, 0, width, 24), fill=theme.accent)
    rounded_rect(draw, (80, 220, width - 80, 520), 36, (*theme.card, 235), (*theme.accent_two, 220), 4)
    draw_centered_text(draw, category.upper(), 280, pick_font(category, 36, bold=True), theme.accent_two, width)
    draw_centered_text(draw, "TELUGU TECH SHORTS", 360, pick_font("brand", 34, bold=True), theme.muted, width)
    rounded_rect(draw, (70, 620, width - 70, 1280), 42, (*theme.background_alt, 240), (*theme.highlight, 230), 5)
    draw_centered_text(draw, telugu_title or title, 760, pick_font(telugu_title or title, 68, bold=True), theme.text, width, width - 200)
    draw_centered_text(draw, title, 1120, pick_font(title, 40), theme.highlight, width, width - 220)
    draw_centered_text(draw, "Learn in Telugu", 1500, pick_font("Learn", 42, bold=True), theme.accent, width)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path, format="JPEG", quality=92)
    return path
