"""
views/home.py

Landing page: what the dashboard is about, the 18 teams as tiles in their kit
colours, and the squad of the picked team (click a player to open the profile).
"""

import streamlit as st

from src.loaders import load_events, load_games, load_teams
from src.logos import crest_img, logo_uri
from src.player_aggregation import POSITION_GROUPS, team_squad
from src.team_colors import team_color, text_on

teams = load_teams().sort_values("nome").reset_index(drop=True)
team_names = dict(zip(teams["team_id"].astype(int), teams["nome"]))
selected = st.session_state.get("home_team")  # team_id of the open squad, or None

# --- Header banner with the league logo ---
# The league logo is white, so the banner is dark in both themes.
league_logo = logo_uri("league")
st.html(f"""
<div style="display:flex;align-items:center;gap:22px;padding:18px 26px;border-radius:14px;
            background:linear-gradient(120deg,#0b1d3a,#14325e);color:#fff;margin-bottom:6px">
  {f'<img src="{league_logo}" alt="Liga Portugal" style="height:76px">' if league_logo else ""}
  <div>
    <div style="font-size:2.2rem;font-weight:800;line-height:1.1">Liga Portugal 2025/26</div>
    <div style="font-size:1.05rem;opacity:0.8;margin-top:4px">Season overview · players · profiles · comparisons</div>
  </div>
</div>
""")

# --- What this is ---
n_matches = len(load_games())
n_events = len(load_events(columns=["type"]))

col1, col2, col3 = st.columns(3)
with col1.container(border=True, height="stretch"):
    st.markdown("**What it is**")
    st.markdown(
        "A scouting dashboard for the Portuguese top flight: player stats, "
        "percentile profiles, heatmaps and head-to-head comparisons."
    )
with col2.container(border=True, height="stretch"):
    st.markdown("**The data**")
    st.markdown(
        f"StatsBomb event data for the full season: {n_matches} matches, "
        f"{len(teams)} teams and {n_events:,} on-ball events. Minutes played are "
        "rebuilt from lineups and substitutions."
    )
with col3.container(border=True, height="stretch"):
    st.markdown("**How to use it**")
    st.markdown(
        "Pick a team below to see its squad, then click a player to open their "
        "profile. **Players** has league rankings and **Compare Players** puts "
        "two players head to head."
    )

# --- Team tiles ---
# Each button gets the class "st-key-team-<id>", styled in the team's kit colour,
# with the crest on a white disc at the top (so e.g. Sporting's green crest
# still shows on a green tile) and the name underneath.
tile_css = []
for tid in team_names:
    bg = team_color(tid)
    fg = text_on(bg)
    dimmed = selected is not None and tid != selected
    crest = logo_uri(tid)
    crest_layers = (
        f'url("{crest}") center 12px / 38px 38px no-repeat, '
        "radial-gradient(circle 25px at 50% 31px, #ffffff 92%, transparent 100%), "
        if crest else ""
    )
    tile_css.append(f"""
    .st-key-team-{tid} button {{
        background: {crest_layers}{bg} !important; color: {fg} !important;
        border: 1px solid rgba(128,128,128,0.35) !important;
        border-radius: 10px; min-height: 104px; padding-top: 62px !important;
        opacity: {0.45 if dimmed else 1};
        {f"box-shadow: 0 0 0 3px {bg}66;" if tid == selected else ""}
    }}
    .st-key-team-{tid} button p {{ color: {fg} !important; font-weight: 700; }}
    .st-key-team-{tid} button:hover {{ opacity: 1; filter: brightness(1.1); }}
    """)
st.html(f"<style>{''.join(tile_css)}</style>")

st.subheader("Teams")
TILES_PER_ROW = 6
team_ids = list(team_names)
for start in range(0, len(team_ids), TILES_PER_ROW):
    for col, tid in zip(st.columns(TILES_PER_ROW), team_ids[start:start + TILES_PER_ROW]):
        if col.button(team_names[tid], key=f"team-{tid}", width="stretch"):
            # clicking the open team again closes its squad
            st.session_state["home_team"] = None if tid == selected else tid
            st.rerun()

# --- Squad of the picked team ---
if selected is None:
    st.info("Pick a team to see its squad.")
    st.stop()

squad = team_squad(selected)
st.html(f"""
<div style="display:flex;align-items:center;gap:14px;margin-top:12px">
  {crest_img(selected, 52)}
  <span style="font-size:1.6rem;font-weight:700">{team_names[selected]} — squad</span>
</div>
""")
st.caption(f"{len(squad)} players, sorted by minutes. Click a name to open their profile.")

for group in POSITION_GROUPS:
    rows = squad[squad["group"] == group].reset_index(drop=True)
    if rows.empty:
        continue
    st.markdown(f"**{group}** ({len(rows)})")
    event = st.dataframe(
        rows,
        hide_index=True,
        width="stretch",
        column_order=["player", "position", "matches", "minutes", "goals", "assists"],
        column_config={
            "player": st.column_config.TextColumn("Player"),
            "position": "Position",
            "matches": st.column_config.NumberColumn("Matches", format="%d"),
            "minutes": st.column_config.NumberColumn("Minutes", format="%d"),
            "goals": st.column_config.NumberColumn("Goals", format="%d"),
            "assists": st.column_config.NumberColumn("Assists", format="%d"),
        },
        on_select="rerun",
        selection_mode="single-cell",
        key=f"squad-{selected}-{group}",
    )
    cells = event.selection.cells
    if cells and cells[0][1] == "player":
        st.session_state["open_player_id"] = int(rows.iloc[cells[0][0]]["player_id"])
        st.switch_page("views/player_detail.py")
