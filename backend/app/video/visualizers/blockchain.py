from __future__ import annotations

from PIL import ImageDraw

from app.video.draw import draw_mixed
from app.video.theme import Theme
from app.video.visualizers._common import caption_strip, ease, panel


def draw(draw: ImageDraw.ImageDraw, *, theme: Theme, region, scene_type: str, t: float, topic: str, body: str, code_text: str = "") -> None:
    x1, y1, x2, y2 = region
    panel(draw, region, theme, theme.highlight)
    draw_mixed(draw, "Blockchain · blocks + hash chain", x1 + 36, y1 + 28, 30, theme.highlight, bold=True)
    progress = ease(t)
    blocks = [
        ("Block 1", "hash: a91f…", "tx: 2"),
        ("Block 2", "hash: 33bc…", "tx: 5"),
        ("Block 3", "hash: 7e02…", "tx: 1"),
    ]
    active = min(len(blocks) - 1, int(progress * len(blocks)))
    for idx, (title, h, tx) in enumerate(blocks):
        on = idx <= active
        bx = x1 + 70 + idx * 300
        by = y1 + 180
        color = theme.success if on else theme.muted
        panel(draw, (bx, by, bx + 250, by + 280), theme, color)
        draw_mixed(draw, title, bx + 40, by + 40, 30, theme.text if on else theme.muted, bold=True)
        draw_mixed(draw, h, bx + 28, by + 110, 24, theme.accent_two if on else theme.muted, bold=True)
        draw_mixed(draw, tx, bx + 70, by + 180, 28, theme.highlight if on else theme.muted, bold=True)
        if idx < len(blocks) - 1 and on:
            ax1, ax2 = bx + 250, bx + 300
            ay = by + 140
            draw.line((ax1, ay, ax2, ay), fill=theme.accent, width=8)
            draw.polygon([(ax2, ay), (ax2 - 18, ay - 12), (ax2 - 18, ay + 12)], fill=theme.accent)

    # Wallet transfer
    wy = y2 - 340
    panel(draw, (x1 + 40, wy, x2 - 40, y2 - 70), theme, theme.accent)
    draw_mixed(draw, "Wallet A", x1 + 80, wy + 50, 28, theme.text, bold=True)
    draw_mixed(draw, "Wallet B", x2 - 260, wy + 50, 28, theme.text, bold=True)
    pulse = int(40 * abs((t * 2) % 2 - 1))
    cx = x1 + 280 + int((x2 - x1 - 560) * progress) + pulse // 4
    draw.ellipse((cx, wy + 120, cx + 70, wy + 190), fill=theme.highlight)
    draw_mixed(draw, "TX", cx + 14, wy + 140, 24, theme.background, bold=True)
    caption_strip(draw, body or topic, (x1, y1, x2, wy + 10), theme)
