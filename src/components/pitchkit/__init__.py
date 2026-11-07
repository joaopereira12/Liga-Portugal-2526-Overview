"""
src/components/pitchkit

Streamlit component that draws PitchKit charts (a React library).
The frontend lives in frontend/ and must be built before running the app:

    cd src/components/pitchkit/frontend
    npm install
    npm run build      # or: npm run watch, during development
"""

from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

_BUILD_DIR = Path(__file__).parent / "frontend" / "dist"
_component = components.declare_component("pitchkit", path=str(_BUILD_DIR))


def _build_available() -> bool:
    if (_BUILD_DIR / "index.html").exists():
        return True
    st.error(
        "The PitchKit component is not built. Run `npm install` and "
        "`npm run build` in `src/components/pitchkit/frontend`."
    )
    return False


def pizza_chart(
    metrics: list[dict],
    series: list[dict],
    groups: dict | None = None,
    max_width: int = 560,
    key: str | None = None,
) -> None:
    """
    Percentile pizza (PizzaChart).

    metrics: [{"id", "label", "group", "min"?, "max"?, "lowerIsBetter"?}]
    series:  [{"id", "label", "values": {metric_id: percentile}}], 1 to 3 players
    groups:  optional colours per group, e.g. {"Attack": {"color": "#e30613"}}
    """
    if _build_available():
        _component(
            kind="pizza", metrics=metrics, series=series, groups=groups,
            maxWidth=max_width, key=key, default=None,
        )


def radar_chart(
    metrics: list[dict],
    series: list[dict],
    max_width: int = 560,
    key: str | None = None,
) -> None:
    """
    Player radar (RadarChart), one shape per player (readable up to 3).

    metrics: [{"id", "label", "min", "max", "lowerIsBetter"?}], one axis each
    series:  [{"id", "label", "values": {metric_id: value}, "color"?}]
    """
    if _build_available():
        _component(
            kind="radar", metrics=metrics, series=series,
            maxWidth=max_width, key=key, default=None,
        )


def pitch_heatmap(
    points: list[list[float]],
    bins: tuple[int, int] = (12, 8),
    color_min: str = "#0f3d24",
    color_max: str = "#fb923c",
    max_points: int = 500,
    key: str | None = None,
) -> None:
    """
    Heatmap on a StatsBomb pitch (120x80).

    points: [[x, y], ...] in StatsBomb coordinates
    bins:   number of grid columns and rows
    max_points: above this number of events the individual dots are not drawn
                (thousands of dots hide the grid)
    """
    if _build_available():
        _component(
            kind="heatmap", points=points, bins=list(bins),
            colorMin=color_min, colorMax=color_max, maxPoints=max_points, key=key, default=None,
        )
