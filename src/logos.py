"""
src/logos.py

Team crests and the Liga Portugal logo, from assets/logos/ (128px PNGs named by
StatsBomb team_id, plus "league" and "league_logo"). They are embedded as base64
data URIs, so they work inside st.html / CSS without enabling static serving.

Sources: TheSportsDB (most crests, league logo) and Wikipedia (Sporting CP,
Tondela, Vitória Guimarães, Nacional). Club crests and the league logo are
trademarks of their owners; check usage rights before publishing the app.
"""

import base64
from functools import lru_cache
from pathlib import Path

LOGO_DIR = Path(__file__).resolve().parent.parent / "assets" / "logos"


@lru_cache(maxsize=None)
def logo_uri(key) -> str | None:
    """Data URI of a logo (team_id or "league"/"league_logo"), or None if missing."""
    try:
        key = int(key)
    except (TypeError, ValueError):
        pass
    path = LOGO_DIR / f"{key}.png"
    if not path.exists():
        return None
    return "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode()


def crest_img(team_id, size: int = 40) -> str:
    """<img> tag for a team crest (empty string if there is no crest)."""
    uri = logo_uri(team_id)
    if uri is None:
        return ""
    return (f'<img src="{uri}" alt="" style="height:{size}px;width:{size}px;'
            f'object-fit:contain;vertical-align:middle">')
