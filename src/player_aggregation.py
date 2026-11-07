"""
src/player_aggregation.py

All data functions for the 3 player pages:
- players.py        (rankings)
- player_detail.py  (individual profile: metrics, pizza, heatmap)
- compare.py        (player comparison)
"""

import pandas as pd
import streamlit as st

from src.loaders import (
    load_events, load_passes, load_shots, load_duels, load_dribbles,
    load_defensive_actions, load_players,
)
from src.minutes import player_minutes

# duel_outcome values that count as a duel won (StatsBomb naming).
# Check against your dataset with: df["duel_outcome"].value_counts()
DUEL_WON = ["Won", "Success", "Success In Play", "Success Out"]


# ---------------------------------------------------------------------------
# General stats per player — used in rankings, profile and comparison
# ---------------------------------------------------------------------------

def _count_events(df: pd.DataFrame, event_type: str, name: str) -> pd.DataFrame:
    """Number of events of one type per player, as a 1-column DataFrame (player_id index)."""
    return (
        df[df["type"] == event_type]
        .groupby("player_id").size().rename(name).to_frame()
    )


@st.cache_data
def player_full_stats() -> pd.DataFrame:
    """
    One row per player, with every metric used on the 3 pages.
    Combines shots, passes, duels, dribbles and defensive actions.
    """
    shots = load_shots()
    passes = load_passes()
    duels = load_duels()
    dribbles = load_dribbles()
    defensive = load_defensive_actions()

    # only the player_id column: far less is read from disk
    n_events = (
        load_events(columns=["player_id"])
        .groupby("player_id").size().rename("total_events")
    )

    shots_agg = shots.groupby("player_id").agg(
        shots=("type", "count"),
        goals=("shot_outcome", lambda s: (s == "Goal").sum()),
        xg=("shot_statsbomb_xg", "sum"),
    )

    passes_agg = passes.groupby("player_id").agg(
        passes=("type", "count"),
        passes_completed=("pass_outcome", lambda s: s.isna().sum()),  # NaN = completed pass
        # .eq(True).sum(), not "sum": these columns are True/NaN objects, and a
        # plain sum of a single True stays True instead of becoming 1
        assists=("pass_goal_assist", lambda s: s.eq(True).sum()),
        key_passes=("pass_shot_assist", lambda s: s.eq(True).sum()),
        crosses=("pass_cross", lambda s: s.eq(True).sum()),
    )
    passes_agg["pass_completion_pct"] = (
        passes_agg["passes_completed"] / passes_agg["passes"] * 100
    ).round(1)

    duels_agg = duels.groupby("player_id").agg(
        duels=("type", "count"),
        duels_won=("duel_outcome", lambda s: s.isin(DUEL_WON).sum()),
    )

    dribbles_agg = dribbles.groupby("player_id").agg(
        dribbles=("type", "count"),
        successful_dribbles=("dribble_outcome", lambda s: (s == "Complete").sum()),
    )

    stats = (
        n_events.to_frame()
        .join(shots_agg, how="left")
        .join(passes_agg, how="left")
        .join(duels_agg, how="left")
        .join(dribbles_agg, how="left")
        .join(_count_events(defensive, "Interception", "interceptions"), how="left")
        .join(_count_events(defensive, "Clearance", "clearances"), how="left")
        .join(_count_events(defensive, "Foul Committed", "fouls_committed"), how="left")
        .join(_count_events(defensive, "Foul Won", "fouls_won"), how="left")
        .fillna(0)
        .reset_index()
    )

    stats = stats.merge(load_players(), on="player_id", how="left")
    return stats


# ---------------------------------------------------------------------------
# Percentiles — for the radar chart and the profile tables (player vs. league)
# ---------------------------------------------------------------------------

RADAR_METRICS = [
    "goals", "xg", "assists", "key_passes", "pass_completion_pct",
    "successful_dribbles", "duels_won", "interceptions", "clearances",
]


@st.cache_data
def player_percentiles(min_events: int = 300) -> pd.DataFrame:
    """
    Percentile (0-100) of each metric, computed among players with at least
    `min_events` total events (filters out substitutes with few minutes; a
    rough proxy, since this predates the minutes calculation).
    """
    stats = player_full_stats()
    stats = stats[stats["total_events"] >= min_events].copy()

    for col in RADAR_METRICS:
        stats[f"{col}_pct"] = stats[col].rank(pct=True) * 100

    return stats


@st.cache_data
def player_radar_data(player_id: int, min_events: int = 300) -> pd.DataFrame | None:
    """Metrics (value + percentile) for 1 player, ready for the radar."""
    perc = player_percentiles(min_events=min_events)
    row = perc[perc["player_id"] == player_id]
    if row.empty:
        return None

    row = row.iloc[0]
    return pd.DataFrame({
        "metric": RADAR_METRICS,
        "value": [row[m] for m in RADAR_METRICS],
        "percentile": [row[f"{m}_pct"] for m in RADAR_METRICS],
    })


# ---------------------------------------------------------------------------
# Heatmap — location of all of a player's events (or by type)
# ---------------------------------------------------------------------------

@st.cache_data
def player_heatmap_data(player_id: int, event_type: str | None = None) -> pd.DataFrame:
    """
    Location (x, y) of a player's events, to draw a heatmap on the pitch.
    event_type=None uses every event that has a location.
    """
    df = load_events(columns=["player_id", "type", "location_x", "location_y"])
    df = df[df["player_id"] == player_id]
    if event_type is not None:
        df = df[df["type"] == event_type]
    return df.dropna(subset=["location_x", "location_y"])[["location_x", "location_y", "type"]]


# ---------------------------------------------------------------------------
# Player comparison
# ---------------------------------------------------------------------------

@st.cache_data
def compare_players_stats(player_ids: list[int]) -> pd.DataFrame:
    stats = player_full_stats()
    return stats[stats["player_id"].isin(player_ids)]


@st.cache_data
def compare_players_radar(player_ids: list[int], min_events: int = 300) -> pd.DataFrame:
    """Percentiles for several players, in long format — ready to overlay on the radar."""
    perc = player_percentiles(min_events=min_events)
    perc = perc[perc["player_id"].isin(player_ids)]

    rows = []
    for _, row in perc.iterrows():
        for m in RADAR_METRICS:
            rows.append({
                "player": row["player"],
                "metric": m,
                "percentile": row[f"{m}_pct"],
                "value": row[m],
            })
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Profile pizza — per-90 and percentage metrics
# ---------------------------------------------------------------------------
# Leaves out the metrics already on the profile cards (goals, xG, assists,
# duels won, interceptions). StatsBomb coordinates: every team attacks
# towards x=120, opponent goal at (120, 40).

# Pizza slices, in chart order (clockwise from the top).
PIZZA_METRICS = [
    {"id": "shots_p90", "label": "Shots p90", "group": "Attack"},
    {"id": "shots_on_target_pct", "label": "Shots on target %", "group": "Attack"},
    {"id": "conversion_pct", "label": "Conversion %", "group": "Attack"},
    {"id": "box_receptions_p90", "label": "Box receptions p90", "group": "Attack"},
    {"id": "pass_completion_pct", "label": "Pass completion %", "group": "Passing"},
    {"id": "key_passes_p90", "label": "Key passes p90", "group": "Passing"},
    {"id": "progressive_passes_p90", "label": "Prog. passes p90", "group": "Passing"},
    {"id": "final_third_passes_p90", "label": "Final third passes p90", "group": "Passing"},
    {"id": "dribble_success_pct", "label": "Dribble success %", "group": "Possession"},
    {"id": "progressive_carries_p90", "label": "Prog. carries p90", "group": "Possession"},
    {"id": "turnovers_p90", "label": "Turnovers p90", "group": "Possession", "lowerIsBetter": True},
    {"id": "obv_p90", "label": "OBV p90", "group": "Possession"},
    {"id": "tackle_success_pct", "label": "Tackles won %", "group": "Defence"},
    {"id": "aerial_win_pct", "label": "Aerials won %", "group": "Defence"},
    {"id": "pressures_p90", "label": "Pressures p90", "group": "Defence"},
    {"id": "recoveries_p90", "label": "Recoveries p90", "group": "Defence"},
]

PIZZA_MIN_MINUTES = 900  # comparison population: outfield players with 900+ min

# Set pieces that do not count towards progressive / final third passes
_EXCLUDED_PASS_TYPES = ["Throw-in", "Corner", "Goal Kick", "Kick Off"]
_SHOT_ON_TARGET = ["Goal", "Saved", "Saved to Post"]
_TACKLE_WON = ["Won", "Success In Play", "Success Out"]


def _distance_to_goal(x: pd.Series, y: pd.Series) -> pd.Series:
    return ((120 - x) ** 2 + (40 - y) ** 2) ** 0.5


def _progressive(x0, y0, x1, y1) -> pd.Series:
    """Action that moves the ball at least 25% closer to the opponent goal."""
    return (x1 > x0) & (_distance_to_goal(x1, y1) <= 0.75 * _distance_to_goal(x0, y0))


def _ratio(num: pd.Series, den: pd.Series, minimum: int) -> pd.Series:
    """num/den as %, empty (NaN) when there are fewer than `minimum` attempts."""
    return (num / den * 100).where(den >= minimum)


@st.cache_data
def player_pizza_stats() -> pd.DataFrame:
    """One row per player with minutes and the PIZZA_METRICS metrics."""
    ev = load_events(columns=[
        "player_id", "type", "location_x", "location_y",
        "pass_end_location_x", "pass_end_location_y", "pass_outcome", "pass_type",
        "pass_shot_assist", "pass_goal_assist", "pass_aerial_won",
        "carry_end_location_x", "carry_end_location_y",
        "shot_outcome", "shot_aerial_won", "clearance_aerial_won",
        "dribble_outcome", "duel_type", "duel_outcome", "obv_total_net",
    ])
    ev = ev.dropna(subset=["player_id"]).copy()
    ev["player_id"] = ev["player_id"].astype(int)
    etype = ev["type"]

    is_pass = etype == "Pass"
    pass_completed = is_pass & ev["pass_outcome"].isna()
    open_play_pass = pass_completed & ~ev["pass_type"].isin(_EXCLUDED_PASS_TYPES)
    is_shot = etype == "Shot"
    is_carry = etype == "Carry"
    is_tackle = (etype == "Duel") & (ev["duel_type"] == "Tackle")
    aerial_won = (
        ev["pass_aerial_won"].eq(True) | ev["shot_aerial_won"].eq(True)
        | ev["clearance_aerial_won"].eq(True)
    )
    in_box = ev["location_x"].ge(102) & ev["location_y"].between(18, 62)

    flags = pd.DataFrame({
        "player_id": ev["player_id"],
        "shots": is_shot,
        "shots_on_target": is_shot & ev["shot_outcome"].isin(_SHOT_ON_TARGET),
        "shot_goals": is_shot & ev["shot_outcome"].eq("Goal"),
        "box_receptions": (etype == "Ball Receipt*") & in_box,
        "passes": is_pass,
        "passes_completed": pass_completed,
        "key_passes": is_pass & (ev["pass_shot_assist"].eq(True) | ev["pass_goal_assist"].eq(True)),
        "progressive_passes": open_play_pass & _progressive(
            ev["location_x"], ev["location_y"], ev["pass_end_location_x"], ev["pass_end_location_y"]),
        "final_third_passes": open_play_pass & ev["location_x"].lt(80) & ev["pass_end_location_x"].ge(80),
        "dribbles": etype == "Dribble",
        "successful_dribbles": (etype == "Dribble") & ev["dribble_outcome"].eq("Complete"),
        "progressive_carries": is_carry & _progressive(
            ev["location_x"], ev["location_y"], ev["carry_end_location_x"], ev["carry_end_location_y"]),
        "turnovers": etype.isin(["Dispossessed", "Miscontrol"]),
        "tackles": is_tackle,
        "tackles_won": is_tackle & ev["duel_outcome"].isin(_TACKLE_WON),
        "aerials_won": aerial_won,
        "aerials_lost": (etype == "Duel") & (ev["duel_type"] == "Aerial Lost"),
        "pressures": etype == "Pressure",
        "recoveries": etype == "Ball Recovery",
    })
    counts = flags.groupby("player_id").sum()
    counts["obv"] = ev.groupby("player_id")["obv_total_net"].sum()

    s = player_minutes().set_index("player_id").join(counts, how="left").fillna(0)
    p90 = 90 / s["minutes"].where(s["minutes"] > 0)

    for col in ["shots", "box_receptions", "key_passes", "progressive_passes",
                "final_third_passes", "progressive_carries", "turnovers",
                "pressures", "recoveries"]:
        s[f"{col}_p90"] = s[col] * p90
    s["obv_p90"] = s["obv"] * p90

    s["shots_on_target_pct"] = _ratio(s["shots_on_target"], s["shots"], 5)
    s["conversion_pct"] = _ratio(s["shot_goals"], s["shots"], 5)
    s["pass_completion_pct"] = _ratio(s["passes_completed"], s["passes"], 50)
    s["dribble_success_pct"] = _ratio(s["successful_dribbles"], s["dribbles"], 5)
    s["tackle_success_pct"] = _ratio(s["tackles_won"], s["tackles"], 5)
    s["aerial_win_pct"] = _ratio(
        s["aerials_won"], s["aerials_won"] + s["aerials_lost"], 5)

    s = s.reset_index().merge(load_players()[["player_id", "position"]], on="player_id", how="left")
    return s


@st.cache_data
def player_pizza_data(player_id: int, min_minutes: int = PIZZA_MIN_MINUTES) -> dict | None:
    """
    Values and percentiles of the pizza metrics for 1 player.

    The percentile compares against outfield players with at least
    `min_minutes` (the player is rated even below that threshold; the page
    warns that the sample is small). Percentile = % of the population below
    the value, with ties counting half. Metrics without a value (too few
    attempts) are left out of "percentiles".
    """
    stats = player_pizza_stats()
    row = stats[stats["player_id"] == player_id]
    if row.empty:
        return None
    row = row.iloc[0]

    pop = stats[(stats["minutes"] >= min_minutes) & (stats["position"] != "Goalkeeper")]
    values, percentiles = {}, {}
    for m in PIZZA_METRICS:
        mid = m["id"]
        v = row[mid]
        values[mid] = None if pd.isna(v) else float(v)
        ref = pop[mid].dropna()
        if pd.isna(v) or ref.empty:
            continue
        below = (ref < v).sum() + 0.5 * (ref == v).sum()
        percentiles[mid] = float(below / len(ref) * 100)

    return {
        "minutes": float(row["minutes"]),
        "matches": int(row["matches"]),
        "values": values,
        "percentiles": percentiles,
        "population": len(pop),
    }


# ---------------------------------------------------------------------------
# Compare page — radar axes on real values
# ---------------------------------------------------------------------------

# Radar axes (a subset of PIZZA_METRICS: 16 axes is too many for a radar).
COMPARE_RADAR_METRICS = [
    "shots_p90", "conversion_pct", "box_receptions_p90",
    "key_passes_p90", "progressive_passes_p90", "pass_completion_pct",
    "dribble_success_pct", "progressive_carries_p90", "turnovers_p90",
    "tackle_success_pct", "aerial_win_pct", "pressures_p90",
]


@st.cache_data
def compare_radar_metrics(min_minutes: int = PIZZA_MIN_MINUTES) -> list[dict]:
    """
    Radar axes for the compare page. Each axis runs from the 5th to the 95th
    percentile of outfield players with `min_minutes`+ (StatsBomb's radar
    convention: the rim is "top 5%"), so the radar plots real values and its
    readout shows real numbers. Values outside the range are pinned to the edge.
    """
    stats = player_pizza_stats()
    pop = stats[(stats["minutes"] >= min_minutes) & (stats["position"] != "Goalkeeper")]
    by_id = {m["id"]: m for m in PIZZA_METRICS}
    axes = []
    for mid in COMPARE_RADAR_METRICS:
        lo, hi = pop[mid].quantile([0.05, 0.95])
        axis = {"id": mid, "label": by_id[mid]["label"], "min": round(float(lo), 2), "max": round(float(hi), 2)}
        if by_id[mid].get("lowerIsBetter"):
            axis["lowerIsBetter"] = True
        axes.append(axis)
    return axes


# ---------------------------------------------------------------------------
# Home page — team squads
# ---------------------------------------------------------------------------

POSITION_GROUPS = ["Goalkeepers", "Defenders", "Midfielders", "Forwards", "Other"]


def position_group(position: str | None) -> str:
    """StatsBomb position (e.g. "Left Wing Back") -> line of the team."""
    position = position or ""
    if position == "Goalkeeper":
        return "Goalkeepers"
    if "Back" in position:  # before "Wing", so wing backs are defenders
        return "Defenders"
    if "Midfield" in position:
        return "Midfielders"
    if any(word in position for word in ("Forward", "Wing", "Striker")):
        return "Forwards"
    return "Other"


@st.cache_data
def team_squad(team_id: int) -> pd.DataFrame:
    """A team's players with position group, matches, minutes, goals and assists."""
    players = load_players()
    squad = players[players["team_id"] == team_id].dropna(subset=["player", "player_id"]).copy()
    squad["player_id"] = squad["player_id"].astype(int)

    totals = player_full_stats()[["player_id", "goals", "assists"]].copy()
    totals["player_id"] = totals["player_id"].astype(int)

    squad = (
        squad.merge(player_minutes(), on="player_id", how="left")
        .merge(totals, on="player_id", how="left")
        .fillna({"minutes": 0, "matches": 0, "goals": 0, "assists": 0})
    )
    squad["group"] = squad["position"].map(position_group)
    return squad.sort_values("minutes", ascending=False).reset_index(drop=True)
