"""
src/team_colors.py

Main (home kit) colour of each Liga Portugal 25/26 team, keyed by
team_id (StatsBomb). Used to colour UI elements.
"""

# team_id -> main colour (hex)
TEAM_COLORS: dict[int, str] = {
    258: "#E30613",    # Benfica
    256: "#00428C",    # FC Porto
    898: "#008057",    # Sporting CP
    259: "#D5001C",    # Sporting Braga
    897: "#1A1A1A",    # Vitória Guimarães (black/white)
    1364: "#C8102E",   # Gil Vicente
    247: "#00843D",    # Moreirense
    1365: "#003B7A",   # Famalicão
    5495: "#FFD100",   # FC Arouca
    894: "#00813E",    # Rio Ave
    2487: "#F5C400",   # Estoril
    6261: "#1A1A1A",   # Casa Pia AC (black/white)
    890: "#1A1A1A",    # Nacional (black/white)
    896: "#D71920",    # Santa Clara
    6263: "#C8102E",   # Estrela Amadora (red/green/white)
    251: "#007A33",    # Tondela
    18242: "#C8102E",  # AVS
    2458: "#D0021B",   # Alverca
}

DEFAULT_COLOR = "#1f8f4e"


def team_color(team_id) -> str:
    """Team colour, or the default colour if the team is unknown."""
    try:
        return TEAM_COLORS.get(int(team_id), DEFAULT_COLOR)
    except (TypeError, ValueError):
        return DEFAULT_COLOR


def hex_to_rgb(color: str) -> tuple[int, int, int]:
    color = color.lstrip("#")
    return tuple(int(color[i:i + 2], 16) for i in (0, 2, 4))


def _luminance(color: str) -> float:
    """Relative luminance (WCAG), from 0 (black) to 1 (white)."""
    def channel(c: int) -> float:
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (channel(c) for c in hex_to_rgb(color))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def readable_in_both_themes(color: str) -> bool:
    """
    True if the colour has reasonable contrast on both light and dark backgrounds.
    Very dark (black) or very light (yellow) colours return False, in which
    case text should use the theme's normal colour.
    """
    # 0.07: dark blues (Porto, Famalicão) were hard to read in dark mode
    return 0.07 <= _luminance(color) <= 0.30


def mix(color: str, target: str, t: float) -> str:
    """Mix `color` with `target` (0 = only color, 1 = only target), returns hex."""
    a, b = hex_to_rgb(color), hex_to_rgb(target)
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(a, b))


def chart_color(color: str) -> str:
    """
    Version of the team colour for fills (charts, bars, borders).
    Near-black colours (Vitória, Casa Pia, Nacional) vanished in dark mode,
    so they become a mid grey.
    """
    return "#6b7280" if _luminance(color) < 0.03 else color


def team_shades(color: str, n: int = 4) -> list[str]:
    """
    `n` shades of the team colour, from darkest to lightest, to tell groups
    apart in a chart (e.g. the 4 pizza groups) while staying on the team colour.
    """
    base = chart_color(color)
    # only lighten (darkening made slices invisible in dark mode);
    # dark colours (e.g. Porto blue) start a little lighter already
    start = 0.0 if _luminance(base) >= 0.07 else 0.2
    steps = [start + 0.55 * i / max(n - 1, 1) for i in range(n)]
    return [mix(base, "#ffffff", t) for t in steps]


# Used when two compared players have (nearly) the same colour
_CONTRAST_FALLBACKS = ["#3b82f6", "#f59e0b", "#10b981"]


def _distance(a: str, b: str) -> float:
    return sum((x - y) ** 2 for x, y in zip(hex_to_rgb(a), hex_to_rgb(b))) ** 0.5


def distinct_color(color: str, other: str, min_distance: float = 120) -> str:
    """
    `color`, unless it is too close to `other` (e.g. Benfica vs Braga, or two
    teammates); then the fallback colour furthest from `other`.
    """
    if _distance(color, other) >= min_distance:
        return color
    return max(_CONTRAST_FALLBACKS, key=lambda c: _distance(c, other))


def text_on(color: str) -> str:
    """Text colour to put on a `color` background: dark on light (yellow), white otherwise."""
    return "#111111" if _luminance(color) > 0.4 else "#ffffff"
