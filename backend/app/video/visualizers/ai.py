from __future__ import annotations

import math

from PIL import ImageDraw

from app.video.draw import draw_mixed
from app.video.theme import Theme
from app.video.visualizers._common import caption_strip, ease, panel


def draw(draw: ImageDraw.ImageDraw, *, theme: Theme, region, scene_type: str, t: float, topic: str, body: str, code_text: str = "") -> None:
    x1, y1, x2, y2 = region
    panel(draw, region, theme, theme.accent)
    draw_mixed(draw, "AI · neural network flow", x1 + 36, y1 + 28, 30, theme.accent_two, bold=True)
    progress = ease(t)

    layers = [
        [(x1 + 140, y1 + 220), (x1 + 140, y1 + 360), (x1 + 140, y1 + 500)],
        [(x1 + 420, y1 + 180), (x1 + 420, y1 + 300), (x1 + 420, y1 + 420), (x1 + 420, y1 + 540)],
        [(x1 + 700, y1 + 260), (x1 + 700, y1 + 400)],
        [(x1 + 920, y1 + 330)],
    ]
    labels = ["Input", "Hidden", "Hidden", "Output"]
    for li, nodes in enumerate(layers):
        draw_mixed(draw, labels[li], nodes[0][0] - 40, y1 + 120, 24, theme.muted, bold=True)
        for ni, (nx, ny) in enumerate(nodes):
            active = progress > (li * 0.22 + ni * 0.03)
            color = theme.highlight if active else theme.muted
            r = 26
            draw.ellipse((nx - r, ny - r, nx + r, ny + r), fill=color)
            if li < len(layers) - 1:
                for tx, ty in layers[li + 1]:
                    alpha_on = progress > (li + 1) * 0.2
                    draw.line((nx, ny, tx, ty), fill=theme.accent if alpha_on else theme.card, width=3)

    # Signal pulse
    pulse_x = x1 + 140 + int((780) * progress)
    pulse_y = y1 + 330 + int(30 * math.sin(progress * 6))
    draw.ellipse((pulse_x - 16, pulse_y - 16, pulse_x + 16, pulse_y + 16), fill=theme.success)

    out = (x1 + 60, y2 - 300, x2 - 60, y2 - 60)
    panel(draw, out, theme, theme.success)
    draw_mixed(draw, "Input → Model → Prediction", x1 + 90, out[1] + 40, 30, theme.text, bold=True)
    result = "ready" if progress > 0.85 else "processing…"
    draw_mixed(draw, f"Output: {result}", x1 + 90, out[1] + 120, 34, theme.success, bold=True)
    caption_strip(draw, body or topic, (x1, y1, x2, out[1] + 10), theme)
