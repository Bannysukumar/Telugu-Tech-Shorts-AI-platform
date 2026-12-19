from __future__ import annotations

from PIL import ImageDraw

from app.video.draw import draw_mixed
from app.video.theme import Theme
from app.video.visualizers._common import caption_strip, ease, mono, panel


DEFAULT_LOOP = [
    "for i in range(3):",
    "    print(i)",
    "# output →",
]


def draw(draw: ImageDraw.ImageDraw, *, theme: Theme, region, scene_type: str, t: float, topic: str, body: str, code_text: str = "") -> None:
    x1, y1, x2, y2 = region
    panel(draw, region, theme, theme.success)
    # Editor chrome
    draw.rectangle((x1, y1, x2, y1 + 64), fill=theme.background_alt)
    for i, color in enumerate(((248, 113, 113), (250, 204, 21), (52, 211, 153))):
        draw.ellipse((x1 + 28 + i * 34, y1 + 20, x1 + 48 + i * 34, y1 + 40), fill=color)
    draw_mixed(draw, "Python · live execution", x1 + 140, y1 + 18, 26, theme.accent_two, bold=True)

    lines = [ln for ln in (code_text or "\n".join(DEFAULT_LOOP)).splitlines() if ln.strip()][:8] or DEFAULT_LOOP
    progress = ease(t)
    visible_lines = max(1, int(len(lines) * min(1.0, progress * 1.4)))
    highlight = min(len(lines) - 1, int(progress * max(len(lines), 1)))
    font = mono()
    y = y1 + 100
    for idx, line in enumerate(lines[:visible_lines]):
        if idx == highlight:
            draw.rounded_rectangle((x1 + 24, y - 8, x2 - 24, y + 44), radius=12, fill=(*theme.highlight, 60))
            draw.rectangle((x1 + 24, y - 8, x1 + 34, y + 44), fill=theme.highlight)
        draw.text((x1 + 56, y), line[:46], font=font, fill=theme.success if idx <= highlight else theme.muted)
        y += 52

    # Variable / output panel
    out_y = y2 - 280
    panel(draw, (x1 + 30, out_y, x2 - 30, y2 - 40), theme, theme.highlight)
    draw_mixed(draw, "Variables / Output", x1 + 56, out_y + 24, 26, theme.highlight, bold=True)
    iteration = min(3, max(0, int(progress * 3.2)))
    draw_mixed(draw, f"i = {iteration}", x1 + 56, out_y + 80, 34, theme.text, bold=True)
    outputs = "  ".join(str(i) for i in range(iteration + 1)) if progress > 0.2 else "…"
    draw_mixed(draw, f"print → {outputs}", x1 + 56, out_y + 140, 30, theme.success, bold=True)
    caption_strip(draw, body or topic or "Code execution", (x1, y1, x2, out_y + 10), theme)
