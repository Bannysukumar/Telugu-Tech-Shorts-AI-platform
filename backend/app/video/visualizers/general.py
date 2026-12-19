from __future__ import annotations

from PIL import ImageDraw

from app.video.draw import draw_mixed, wrap_text, pick_font, measure_mixed
from app.video.theme import Theme
from app.video.visualizers._common import caption_strip, ease, panel


def draw(draw: ImageDraw.ImageDraw, *, theme: Theme, region, scene_type: str, t: float, topic: str, body: str, code_text: str = "") -> None:
    x1, y1, x2, y2 = region
    panel(draw, region, theme, theme.accent)
    draw_mixed(draw, topic or "Tech concept", x1 + 40, y1 + 28, 34, theme.highlight, bold=True)
    progress = ease(t)

    steps = [p.strip() for p in (body or "").replace("।", ".").split(".") if p.strip()][:3]
    if not steps:
        steps = ["Concept", "How it works", "Why it matters"]
    for idx, step in enumerate(steps):
        local = ease(max(0.0, min(1.0, progress * 1.5 - idx * 0.2)))
        y = y1 + 140 + idx * 260
        x = x1 + 40 + int((1 - local) * 50)
        panel(draw, (x, y, x2 - 40, y + 220), theme, [theme.accent, theme.highlight, theme.success][idx % 3])
        draw.ellipse((x + 28, y + 60, x + 108, y + 140), fill=[theme.accent, theme.highlight, theme.success][idx % 3])
        draw_mixed(draw, str(idx + 1), x + 55, y + 80, 36, theme.background, bold=True)
        font = pick_font(step, 30)
        lines = wrap_text(step, font, x2 - x - 200, draw)[:3]
        ty = y + 50
        for line in lines:
            draw_mixed(draw, line, x + 140, ty, 30, theme.text, bold=True)
            ty += 40
        if idx < len(steps) - 1:
            ax = (x1 + x2) // 2
            draw.polygon([(ax - 14, y + 220), (ax + 14, y + 220), (ax, y + 248)], fill=theme.highlight)

    caption_strip(draw, body or topic, region, theme)
