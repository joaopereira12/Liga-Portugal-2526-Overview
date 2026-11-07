"""
views/compare.py

Head-to-head comparison of 2 players:
player A card | PitchKit radar | player B card, with a mirrored stats table below.
"""

import html

import pandas as pd
import streamlit as st

from src.components.pitchkit import radar_chart
from src.loaders import load_players, load_teams
from src.logos import crest_img
from src.player_aggregation import (
    PIZZA_METRICS, compare_radar_metrics, player_full_stats, player_pizza_data,
)
from src.team_colors import (
    chart_color, distinct_color, hex_to_rgb, readable_in_both_themes, team_color,
)

st.title("🆚 Player Comparison")

players = load_players().dropna(subset=["player"]).sort_values("player")
names = dict(zip(players["player_id"].astype(int), players["player"]))
ids = list(names)
team_names = dict(zip(load_teams()["team_id"], load_teams()["nome"]))

stats = player_full_stats().copy()
stats["player_id"] = stats["player_id"].astype(int)
stats = stats.set_index("player_id")

# Both pickers start empty: nothing is shown until the user picks players.
# Exception: the profile's "Compare" button sends a player (one-shot
# "compare_open_a"), who starts as Player A; Player B is left to pick.
opened_a = st.session_state.pop("compare_open_a", None)
if opened_a in names:
    st.session_state["compare_a"] = opened_a
    st.session_state["compare_b"] = None

# Row 1: the pickers. Row 2: card | radar | card, with the radar vertically
# centred on the cards.
pick_a, _, pick_b = st.columns([1, 2, 1])
with pick_a:
    pid_a = st.selectbox("Player A", ids, index=None, placeholder="Pick a player",
                         format_func=names.get, key="compare_a")
with pick_b:
    pid_b = st.selectbox("Player B", ids, index=None, placeholder="Pick a player",
                         format_func=names.get, key="compare_b")

col_a, col_radar, col_b = st.columns([1, 2, 1], vertical_alignment="center")


def player_info(pid: int) -> dict:
    """Everything the page shows for one player."""
    row = stats.loc[pid] if pid in stats.index else None
    pizza = player_pizza_data(pid) or {"minutes": 0.0, "matches": 0, "values": {}}
    team_id = row["team_id"] if row is not None else None
    return {
        "name": names[pid],
        "team_id": team_id,
        "row": row,
        "pizza": pizza,
        "team": team_names.get(team_id, "—") if pd.notna(team_id) else "—",
        "position": row["position"] if row is not None and pd.notna(row["position"]) else "—",
        "color": chart_color(team_color(team_id)),
    }


a = player_info(pid_a) if pid_a is not None else None
b = player_info(pid_b) if pid_b is not None else None
# second player switches colour when both teams share one (or they are teammates)
if a and b:
    b["color"] = distinct_color(b["color"], a["color"])


def card_css(side: str, color: str) -> str:
    r, g, bl = hex_to_rgb(color)
    value_color = color if readable_in_both_themes(color) else "inherit"
    return f"""
    .st-key-card-{side} {{
        background: linear-gradient(160deg, rgba({r},{g},{bl},0.14), rgba({r},{g},{bl},0.03));
        border: 1px solid rgba(128,128,128,0.28);
        border-top: 5px solid {color};
        border-radius: 12px;
        padding: 1rem 1.1rem;
    }}
    .st-key-card-{side} [data-testid="stMetricLabel"] p {{
        font-weight: 600; text-transform: uppercase; letter-spacing: 0.04em;
        font-size: 0.75rem; opacity: 0.8;
    }}
    .st-key-card-{side} [data-testid="stMetricValue"] {{
        color: {value_color}; font-weight: 700; font-size: 1.6rem;
    }}
    """


st.html("<style>" + "".join(card_css(side, p["color"]) for side, p in (("a", a), ("b", b)) if p) + "</style>")


def render_card(col, side: str, p: dict) -> None:
    row = p["row"]
    with col.container(key=f"card-{side}"):
        st.html(crest_img(p["team_id"], 52))
        st.markdown(f"### {p['name']}")
        st.caption(f"{p['position']} · {p['team']}")
        st.caption(f"{p['pizza']['minutes']:.0f} min · {p['pizza']['matches']} matches")
        kpis = [
            ("Goals", int(row["goals"]) if row is not None else 0),
            ("xG", f"{row['xg']:.2f}" if row is not None else "0.00"),
            ("Assists", int(row["assists"]) if row is not None else 0),
            ("Duels won", int(row["duels_won"]) if row is not None else 0),
            ("Interceptions", int(row["interceptions"]) if row is not None else 0),
        ]
        for label, value in kpis:
            st.metric(label, value)


if a:
    render_card(col_a, "a", a)
if b:
    render_card(col_b, "b", b)

# --- Radar (middle column) ---
with col_radar:
    if a is None or b is None:
        st.info("Pick two players to compare.")
    elif pid_a == pid_b:
        st.warning("Pick two different players to compare.")
    else:
        axes = compare_radar_metrics()
        radar_chart(
            metrics=axes,
            series=[
                {
                    "id": side,
                    "label": p["name"],
                    "values": {ax["id"]: p["pizza"]["values"].get(ax["id"]) for ax in axes},
                    "color": p["color"],
                }
                for side, p in (("a", a), ("b", b))
            ],
            key="compare_radar",
        )
        
        if "Goalkeeper" in (a["position"], b["position"]):
            st.caption("These are outfield metrics, so they say little about a goalkeeper.")

# --- Mirrored stats table (only once two different players are picked) ---
if a is None or b is None or pid_a == pid_b:
    st.stop()

SEASON_ROWS = [
    ("minutes", "Minutes", "{:.0f}", False),
    ("matches", "Matches", "{:.0f}", False),
    ("goals", "Goals", "{:.0f}", False),
    ("xg", "xG", "{:.2f}", False),
    ("assists", "Assists", "{:.0f}", False),
]
SECTIONS = {"Season": SEASON_ROWS}
for m in PIZZA_METRICS:
    fmt = "{:.1f}%" if m["id"].endswith("_pct") else "{:.2f}"
    SECTIONS.setdefault(m["group"], []).append(
        (m["id"], m["label"], fmt, bool(m.get("lowerIsBetter")))
    )


def metric_value(p: dict, metric_id: str):
    if metric_id in ("minutes", "matches"):
        return p["pizza"][metric_id]
    if metric_id in ("goals", "xg", "assists"):
        return None if p["row"] is None else float(p["row"][metric_id])
    return p["pizza"]["values"].get(metric_id)


def table_row(label: str, va, vb, fmt: str, lower_better: bool) -> str:
    """One row: A value | A bar (grows left) | metric | B bar | B value."""
    a_wins = b_wins = False
    if va is not None and vb is not None and va != vb:
        a_wins = (va < vb) if lower_better else (va > vb)
        b_wins = not a_wins
    top = max(max(va or 0, 0), max(vb or 0, 0)) or 1

    def bar(v, color, wins):
        width = 0 if v is None else max(v, 0) / top * 100
        return f'<div style="width:{width:.0f}%;background:{color};opacity:{1 if wins else 0.4}"></div>'

    def val(v, color, wins):
        text = "–" if v is None else fmt.format(v)
        style = f' style="color:{color}"' if wins and readable_in_both_themes(color) else ""
        return f'<span class="{"win" if wins else ""}"{style}>{text}</span>'

    arrow = " ↓" if lower_better else ""
    return (
        f'<tr><td class="val a">{val(va, a["color"], a_wins)}</td>'
        f'<td class="bar a">{bar(va, a["color"], a_wins)}</td>'
        f'<td class="label">{html.escape(label)}{arrow}</td>'
        f'<td class="bar b">{bar(vb, b["color"], b_wins)}</td>'
        f'<td class="val b">{val(vb, b["color"], b_wins)}</td></tr>'
    )


rows = [
    f'<tr class="head"><td colspan="2" class="val a">{html.escape(a["name"])}</td><td></td>'
    f'<td colspan="2" class="val b">{html.escape(b["name"])}</td></tr>'
]
for section, metrics in SECTIONS.items():
    rows.append(f'<tr class="section"><td colspan="5">{section}</td></tr>')
    for mid, label, fmt, lower_better in metrics:
        rows.append(table_row(label, metric_value(a, mid), metric_value(b, mid), fmt, lower_better))

st.divider()
st.html(f"""
<style>
.cmp {{ width: 100%; border-collapse: collapse; font-size: 0.92rem; }}
.cmp td {{ padding: 6px 10px; border-bottom: 1px solid rgba(128,128,128,0.18); }}
.cmp .val {{ width: 12%; font-variant-numeric: tabular-nums; white-space: nowrap; }}
.cmp .val.a {{ text-align: right; }}
.cmp .val.b {{ text-align: left; }}
.cmp .bar {{ width: 26%; }}
.cmp .bar div {{ height: 10px; border-radius: 5px; }}
.cmp .bar.a div {{ margin-left: auto; }}
.cmp .label {{ width: 24%; text-align: center; opacity: 0.85; white-space: nowrap; }}
.cmp .win {{ font-weight: 700; }}
.cmp tr.head td {{ font-weight: 700; font-size: 1rem; border-bottom: 2px solid rgba(128,128,128,0.35); }}
.cmp tr.section td {{
    font-weight: 700; font-size: 0.75rem; letter-spacing: 0.06em; text-transform: uppercase;
    opacity: 0.65; padding-top: 16px; text-align: center; border-bottom: none;
}}
</style>
<table class="cmp">{"".join(rows)}</table>
""")
st.caption("Bars compare the two players on each row. The stronger value is bold. ↓ means lower is better.")
