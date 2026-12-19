from __future__ import annotations

from PIL import ImageDraw

from app.video.draw import draw_mixed
from app.video.theme import Theme
from app.video.visualizers._common import caption_strip, ease, panel


def draw(draw: ImageDraw.ImageDraw, *, theme: Theme, region, scene_type: str, t: float, topic: str, body: str, code_text: str = "") -> None:
    x1, y1, x2, y2 = region
    panel(draw, region, theme, theme.danger)
    draw_mixed(draw, "Cybersecurity · encrypt & auth", x1 + 36, y1 + 28, 30, theme.danger, bold=True)
    progress = ease(t)

    # User → lock → server
    stages = [
        (x1 + 100, "User", "password"),
        (x1 + 400, "Encrypt", "••••••••"),
        (x1 + 700, "Server", "verify ✓" if progress > 0.7 else "check…"),
    ]
    active = min(2, int(progress * 3))
    for idx, (sx, title, detail) in enumerate(stages):
        on = idx <= active
        color = theme.success if on else theme.muted
        panel(draw, (sx, y1 + 180, sx + 240, y1 + 420), theme, color)
        draw_mixed(draw, title, sx + 60, y1 + 230, 30, theme.text if on else theme.muted, bold=True)
        draw_mixed(draw, detail, sx + 40, y1 + 320, 26, theme.highlight if on else theme.muted, bold=True)
        if idx < 2 and on:
            ax = sx + 240
            ay = y1 + 300
            draw.line((ax, ay, ax + 60, ay), fill=theme.accent, width=8)
            draw.polygon([(ax + 60, ay), (ax + 42, ay - 12), (ax + 42, ay + 12)], fill=theme.accent)

    # Shield
    shield_x = (x1 + x2) // 2
    sy = y2 - 360
    draw.polygon(
        [
            (shield_x, sy),
            (shield_x + 120, sy + 60),
            (shield_x + 90, sy + 200),
            (shield_x, sy + 250),
            (shield_x - 90, sy + 200),
            (shield_x - 120, sy + 60),
        ],
        fill=(*theme.success, 220) if progress > 0.55 else (*theme.muted, 180),
    )
    draw_mixed(draw, "SAFE", shield_x - 40, sy + 100, 32, theme.background, bold=True)
    caption_strip(draw, body or topic, (x1, y1, x2, sy - 10), theme)
