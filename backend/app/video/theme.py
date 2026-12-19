from dataclasses import dataclass


@dataclass(frozen=True)
class Theme:
    name: str
    background: tuple[int, int, int]
    background_alt: tuple[int, int, int]
    card: tuple[int, int, int]
    accent: tuple[int, int, int]
    accent_two: tuple[int, int, int]
    text: tuple[int, int, int]
    muted: tuple[int, int, int]
    highlight: tuple[int, int, int]
    success: tuple[int, int, int]
    danger: tuple[int, int, int]


THEMES = {
    "navy_violet": Theme(
        name="navy_violet",
        background=(8, 14, 32),
        background_alt=(16, 26, 54),
        card=(22, 34, 68),
        accent=(124, 92, 255),
        accent_two=(56, 189, 248),
        text=(241, 245, 255),
        muted=(164, 178, 214),
        highlight=(250, 204, 21),
        success=(52, 211, 153),
        danger=(248, 113, 113),
    )
}


def get_theme(name: str | None = None) -> Theme:
    return THEMES.get(name or "navy_violet", THEMES["navy_violet"])
