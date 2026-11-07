"""
views/players.py

Rankings page: general stats for every player,
with rankings for goals, interceptions, assists, etc.
"""

import streamlit as st

from src.loaders import load_teams
from src.player_aggregation import player_full_stats
from src.viz import plot_ranking_bar

st.title("⚽ Players — General Stats")

stats = player_full_stats()

filters = st.session_state.get("filters", {})
if filters.get("teams"):
    teams = load_teams()
    selected_team_ids = teams[teams["nome"].isin(filters["teams"])]["team_id"]
    stats = stats[stats["team_id"].isin(selected_team_ids)]

st.subheader("Full table")
st.caption("Click a player's name to open their profile.")

VISIBLE_COLUMNS = [
    "player", "position", "goals", "xg", "assists", "key_passes",
    "pass_completion_pct", "successful_dribbles", "duels_won",
    "interceptions", "clearances", "fouls_committed",
]

# player_id stays in the table (so we know which player was clicked) but is
# hidden with column_order. reset_index makes the row position match .iloc.
table = stats.sort_values("goals", ascending=False).reset_index(drop=True)

event = st.dataframe(
    table,
    width="stretch",
    hide_index=True,
    column_order=VISIBLE_COLUMNS,
    column_config={
        "player": st.column_config.TextColumn("Player"),
        "position": "Position",
        "goals": "Goals",
        "xg": st.column_config.NumberColumn("xG", format="%.2f"),
        "assists": "Assists",
        "key_passes": "Key passes",
        "pass_completion_pct": st.column_config.NumberColumn("Pass %", format="%.1f"),
        "successful_dribbles": "Dribbles",
        "duels_won": "Duels won",
        "interceptions": "Interceptions",
        "clearances": "Clearances",
        "fouls_committed": "Fouls",
    },
    on_select="rerun",
    selection_mode="single-cell",  # click a cell, without a checkbox column
    key="players_table",
)

# Only reacts to clicks in the name column; clicks in other columns are ignored.
cells = event.selection.cells
if cells:
    row_idx, column = cells[0]
    if column == "player":
        # one-shot: the profile page reads and removes it
        st.session_state["open_player_id"] = int(table.iloc[row_idx]["player_id"])
        st.switch_page("views/player_detail.py")

st.divider()
st.subheader("Rankings")

col1, col2 = st.columns(2)

METRIC_LABELS = {
    "goals": "Goals", "xg": "xG", "assists": "Assists",
    "key_passes": "Key passes", "successful_dribbles": "Successful dribbles",
    "duels_won": "Duels won", "interceptions": "Interceptions",
    "clearances": "Clearances",
}

with col1:
    metric = st.selectbox(
        "Metric",
        options=list(METRIC_LABELS),
        format_func=lambda x: METRIC_LABELS[x],
    )
with col2:
    top_n = st.slider("Top N", min_value=5, max_value=30, value=15)

fig = plot_ranking_bar(
    stats, x_col=metric, y_col="player",
    title=f"Top {top_n} — {METRIC_LABELS[metric]}", top_n=top_n,
)
st.plotly_chart(fig, use_container_width=True)
