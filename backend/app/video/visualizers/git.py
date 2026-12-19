from __future__ import annotations

from PIL import ImageDraw

from app.video.draw import draw_mixed
from app.video.theme import Theme
from app.video.visualizers._common import caption_strip, ease, panel


def draw(draw: ImageDraw.ImageDraw, *, theme: Theme, region, scene_type: str, t: float, topic: str, body: str, code_text: str = "") -> None:
    x1, y1, x2, y2 = region
    panel(draw, region, theme, theme.accent_two)
    draw_mixed(draw, "Git / GitHub workflow", x1 + 40, y1 + 28, 32, theme.accent_two, bold=True)
    progress = ease(t)

    # Main branch line
    mid_y = y1 + 280
    draw.line((x1 + 80, mid_y, x2 - 80, mid_y), fill=theme.accent, width=10)
    commits = [
        (x1 + 160, "init"),
        (x1 + 360, "add"),
        (x1 + 560, "commit"),
        (x1 + 760, "push"),
    ]
    active = min(len(commits) - 1, int(progress * len(commits)))
    for idx, (cx, label) in enumerate(commits):
        on = idx <= active
        color = theme.success if on else theme.muted
        r = 28 if idx == active else 22
        draw.ellipse((cx - r, mid_y - r, cx + r, mid_y + r), fill=color)
        draw_mixed(draw, label, cx - 40, mid_y + 50, 24, theme.text if on else theme.muted, bold=True)

    # Feature branch animation
    branch_y = mid_y - 160
    if progress > 0.35:
        bx = commits[1][0]
        draw.line((bx, mid_y, bx, branch_y), fill=theme.highlight, width=8)
        draw.line((bx, branch_y, commits[2][0], branch_y), fill=theme.highlight, width=8)
        draw.ellipse((commits[2][0] - 22, branch_y - 22, commits[2][0] + 22, branch_y + 22), fill=theme.highlight)
        draw_mixed(draw, "feature", commits[2][0] - 50, branch_y - 60, 24, theme.highlight, bold=True)

    # Merge animation
    if progress > 0.7:
        mx = commits[3][0]
        draw.line((commits[2][0], branch_y, mx, mid_y), fill=theme.success, width=8)
        draw_mixed(draw, "merge ✓", mx - 60, mid_y - 90, 28, theme.success, bold=True)

    # Terminal strip
    term = (x1 + 40, y2 - 320, x2 - 40, y2 - 60)
    panel(draw, term, theme, theme.success)
    cmds = (code_text or "git init\ngit add .\ngit commit -m 'first'\ngit push").splitlines()[:4]
    y = term[1] + 30
    shown = max(1, int(len(cmds) * progress + 1))
    for line in cmds[:shown]:
        draw_mixed(draw, f"$ {line[:40]}", term[0] + 28, y, 26, theme.success, bold=True)
        y += 48
    caption_strip(draw, body or topic, (x1, y1, x2, term[1] + 20), theme)
