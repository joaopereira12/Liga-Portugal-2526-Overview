"""
views/player_detail.py

Individual profile: identity, KPI cards, percentile pizza (per-90 and %
metrics) + heatmap (PitchKit) side by side, and metric tables by phase of play.
"""

import html

import pandas as pd
import streamlit as st

from src.loaders import load_players, load_teams
from src.logos import crest_img
from src.components.pitchkit import pitch_heatmap, pizza_chart
from src.player_aggregation import (
    PIZZA_METRICS, PIZZA_MIN_MINUTES, player_full_stats, player_heatmap_data,
    player_pizza_data, player_radar_data,
)
from src.team_colors import (
    chart_color, hex_to_rgb, mix, readable_in_both_themes, team_color, team_shades,
)

# Page styling. Containers with key="kpi-..." / key="panel-..." get the CSS
# class "st-key-<key>", which we use as a stable selector.
# Semi-transparent colours so it works in both light and dark themes.
# The accent colours (cards, borders, charts, bars) are the player's team
# colours and are set further down, once the team is known.
st.html("""
<style>
[class*="st-key-panel-"] {
    background: rgba(128,128,128,0.06);
    border: 1px solid rgba(128,128,128,0.28) !important;
    border-radius: 12px;
    box-shadow: 0 2px 6px rgba(0,0,0,0.06);
}
</style>
""")

players = load_players().dropna(subset=["player"]).sort_values("player")
names = dict(zip(players["player_id"].astype(int), players["player"]))
ids = list(names.keys())

# Initial player: 1) ?player_id=... in the URL (shared link), or 2) a player
# opened from another page (one-shot "open_player_id", e.g. a click in the
# rankings table). Opening the page from the menu starts with no player picked.
PICKER = "profile_player"  # widget key; its value is set directly, not via index


def parse_player_id(raw) -> int | None:
    try:
        pid = int(float(raw))  # float() also accepts "31015.0"
    except (TypeError, ValueError):
        st.warning(f"Invalid player_id in the URL: {raw!r}.")
        return None
    if pid not in ids:
        st.warning(f"Player with id {pid} does not exist in dim_jogadores.")
        return None
    return pid


opened = st.session_state.pop("open_player_id", None)
url_value = st.query_params.get("player_id")
if opened is not None:
    # explicit request from another page: always wins
    st.session_state[PICKER] = parse_player_id(opened)
elif url_value is not None and url_value != st.session_state.get("_profile_url"):
    # a link this session has not synced yet (e.g. a shared URL)
    st.session_state[PICKER] = parse_player_id(url_value)

player_id = st.selectbox(
    "Pick a player",
    options=ids,
    index=None,
    placeholder="Pick a player",
    format_func=lambda i: names[i],
    key=PICKER,
)

if player_id is None:
    st.query_params.clear()
    st.info("Pick a player to see their profile.")
    st.stop()

# keep the URL shareable and in sync (and drop the helper "player" parameter)
st.session_state["_profile_url"] = str(player_id)
if dict(st.query_params) != {"player_id": str(player_id)}:
    st.query_params.from_dict({"player_id": str(player_id)})
selected_name = names[player_id]

stats = player_full_stats()
row = stats[stats["player_id"] == player_id]

if row.empty:
    st.warning("Not enough data for this player.")
    st.stop()

row = row.iloc[0]

teams = dict(zip(load_teams()["team_id"], load_teams()["nome"]))
team = teams.get(row["team_id"], "—") if pd.notna(row["team_id"]) else "—"
position = row["position"] if pd.notna(row["position"]) else "—"

radar_data = player_radar_data(player_id)
percentiles = (
    dict(zip(radar_data["metric"], radar_data["percentile"]))
    if radar_data is not None else {}
)

# --- Player's team colours: cards, borders, charts and bars ---
team_hex = team_color(row["team_id"])
accent = chart_color(team_hex)  # black -> grey, so it shows in dark mode
r, g, b = hex_to_rgb(team_hex)
# value text in the team colour only if it reads in both light and dark themes
value_color = team_hex if readable_in_both_themes(team_hex) else "inherit"
st.html(f"""
<style>
[class*="st-key-panel-"] {{
    border-top: 3px solid {accent} !important;
}}
[class*="st-key-kpi-"] {{
    background: linear-gradient(135deg, rgba({r},{g},{b},0.18), rgba({r},{g},{b},0.05));
    border: 1px solid rgba(128,128,128,0.35);
    border-left: 6px solid {accent};
    border-radius: 10px;
    padding: 0.75rem 1rem;
    box-shadow: 0 2px 6px rgba(0,0,0,0.08);
}}
[class*="st-key-kpi-"] [data-testid="stMetricLabel"] p {{
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    font-size: 0.8rem;
    opacity: 0.8;
}}
[class*="st-key-kpi-"] [data-testid="stMetricValue"] {{
    color: {value_color};
    font-weight: 700;
}}
</style>
""")

# --- Header: identity + compare button ---
head_left, head_right = st.columns([5, 1], vertical_alignment="center")
with head_left:
    st.html(f"""
    <div style="display:flex;align-items:center;gap:16px;margin:4px 0 8px">
      {crest_img(row["team_id"], 64)}
      <div>
        <div style="font-size:2.1rem;font-weight:700;line-height:1.15">{html.escape(selected_name)}</div>
        <div style="opacity:0.65;margin-top:2px">{html.escape(position)} · {html.escape(team)}</div>
      </div>
    </div>
    """)
with head_right:
    if st.button("Compare", icon=":material/compare_arrows:", width="stretch",
                 help=f"Open the compare page with {selected_name} as Player A"):
        # one-shot: the compare page reads and removes it
        st.session_state["compare_open_a"] = player_id
        st.switch_page("views/compare.py")

# --- KPI cards ---
kpis = [
    ("Goals", int(row["goals"])),
    ("xG", f"{row['xg']:.2f}"),
    ("Assists", int(row["assists"])),
    ("Duels Won", int(row["duels_won"])),
    ("Interceptions", int(row["interceptions"])),
]
for i, (col, (label, value)) in enumerate(zip(st.columns(len(kpis)), kpis)):
    with col.container(key=f"kpi-{i}"):
        st.metric(label, value)

# Metric groups for the tables below the pizza/heatmap: (column, label, format)
GROUPS = {
    "Attack": [
        ("shots", "Shots", "{:.0f}"),
        ("goals", "Goals", "{:.0f}"),
        ("xg", "xG", "{:.2f}"),
        ("successful_dribbles", "Successful dribbles", "{:.0f}"),
        ("fouls_won", "Fouls won", "{:.0f}"),
    ],
    "Passing": [
        ("passes", "Passes", "{:.0f}"),
        ("pass_completion_pct", "Pass completion %", "{:.1f}%"),
        ("assists", "Assists", "{:.0f}"),
        ("key_passes", "Key passes", "{:.0f}"),
        ("crosses", "Crosses", "{:.0f}"),
    ],
    "Defence": [
        ("duels", "Duels", "{:.0f}"),
        ("duels_won", "Duels won", "{:.0f}"),
        ("interceptions", "Interceptions", "{:.0f}"),
        ("clearances", "Clearances", "{:.0f}"),
        ("fouls_committed", "Fouls committed", "{:.0f}"),
    ],
}


def group_table(metrics: list[tuple[str, str, str]]) -> pd.DataFrame:
    """Value + percentile (when available) for each metric in the group."""
    return pd.DataFrame({
        "Metric": [label for _, label, _ in metrics],
        "Value": [fmt.format(row[col]) for col, _, fmt in metrics],
        "Percentile": [percentiles.get(col) for col, _, _ in metrics],
    })


col_pizza, col_heatmap = st.columns(2)

# --- Percentile pizza (per-90 and % metrics, see PIZZA_METRICS) ---
with col_pizza.container(border=True, key="panel-pizza"):
    st.subheader("Profile")
    pizza = player_pizza_data(player_id)

    if position == "Goalkeeper":
        st.info("The pizza compares outfield players — it does not apply to goalkeepers.")
    elif pizza is None or pizza["minutes"] == 0:
        st.info("No minutes recorded for this player.")
    else:
        if pizza["minutes"] < PIZZA_MIN_MINUTES:
            st.warning(
                f"Only {pizza['minutes']:.0f} minutes played — small sample, "
                "the percentiles may be misleading."
            )
        pizza_chart(
            metrics=PIZZA_METRICS,
            series=[{
                "id": str(player_id),
                "label": selected_name,
                "values": {m: round(p) for m, p in pizza["percentiles"].items()},
            }],
            # one shade of the team colour per group (Attack, Passing, Possession, Defence)
            groups={
                group: {"color": shade}
                for group, shade in zip(
                    dict.fromkeys(m["group"] for m in PIZZA_METRICS),
                    team_shades(team_hex, 4),
                )
            },
            key="pizza",
        )

# --- Heatmap ---
with col_heatmap.container(border=True, key="panel-heatmap"):
    st.subheader("Heatmap")
    heatmap_data = player_heatmap_data(player_id)  # every event with a location

    if len(heatmap_data) > 5:
        pitch_heatmap(
            heatmap_data[["location_x", "location_y"]].round(1).values.tolist(),
            # busiest zones in the team colour (slightly lighter, so they
            # stand out on the dark grass)
            color_max=mix(accent, "#ffffff", 0.2),
            key="heatmap",
        )
    else:
        st.info("Not enough data to draw the heatmap.")

st.divider()

# --- Tables by phase of play ---
for col, (group_name, metrics) in zip(st.columns(len(GROUPS)), GROUPS.items()):
    with col.container(border=True, key=f"panel-{group_name.lower()}"):
        st.markdown(f"**{group_name}**")
        st.dataframe(
            group_table(metrics),
            hide_index=True,
            width="stretch",
            column_config={
                "Percentile": st.column_config.ProgressColumn(
                    "Percentile", min_value=0, max_value=100, format="%.0f",
                    color=accent,
                ),
            },
        )
