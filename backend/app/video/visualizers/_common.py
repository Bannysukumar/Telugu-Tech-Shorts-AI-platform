from __future__ import annotations

from PIL import ImageDraw

from app.video.draw import draw_mixed, measure_mixed, pick_font, rounded_rect, wrap_text
from app.video.fonts import load_font, mono_font_path
from app.video.theme import Theme


def panel(draw, box, theme: Theme, border=None) -> None:
    rounded_rect(draw, box, 28, (*theme.card, 245), (*(border or theme.accent), 210), 3)


def caption_strip(draw, text: str, region, theme: Theme, y_offset: int = 0) -> None:
    x1, y1, x2, y2 = region
    box = (x1 + 20, y2 - 120 - y_offset, x2 - 20, y2 - 24 - y_offset)
    rounded_rect(draw, box, 20, (*theme.background_alt, 235), (*theme.accent_two, 160), 2)
    font = pick_font(text, 28)
    lines = wrap_text(text, font, x2 - x1 - 80, draw)[:2]
    y = box[1] + 24
    for line in lines:
        lw, _ = measure_mixed(draw, line, 28, False)
        draw_mixed(draw, line, (x1 + x2) / 2 - lw / 2, y, 28, theme.text)
        y += 34


def mono():
    return load_font(mono_font_path(), 30)


def ease(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3
