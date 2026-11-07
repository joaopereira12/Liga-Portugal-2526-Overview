"""
src/minutes.py

Minutes played per player, rebuilt from the StatsBomb events:
- starters: "Starting XI" event (tactics column, holding the lineup)
- subs on/off: "Substitution" events (player goes off, substitution_replacement comes on)
- red cards: foul_committed_card "Red Card" / "Second Yellow"
- length of each half: "Half End" events

Limitations: red cards from "Bad Behaviour" events are not detected (the dataset
lacks the card column for those events), and a substitution only stores the
incoming player's name, which is matched against events from the same
match/team (or against dim_jogadores).
"""

import ast

import pandas as pd
import streamlit as st

from src.loaders import load_events, load_players

# Minute (cumulative, StatsBomb style) at which each period starts
PERIOD_START_MIN = {1: 0, 2: 45, 3: 90, 4: 105}


def _match_clock(ev: pd.DataFrame) -> pd.DataFrame:
    """Start (in seconds of play) and end of each period, per match."""
    he = ev[ev["type"] == "Half End"].copy()
    he["t"] = he["minute"] * 60 + he["second"]
    clock = he.groupby(["match_id", "period"])["t"].max().reset_index(name="clock_end")
    clock["clock_start"] = clock["period"].map(PERIOD_START_MIN) * 60
    clock["duration"] = (clock["clock_end"] - clock["clock_start"]).clip(lower=0)
    clock = clock.sort_values(["match_id", "period"])
    # seconds of play already elapsed before each period starts
    clock["offset"] = clock.groupby("match_id")["duration"].cumsum() - clock["duration"]
    return clock


def _elapsed(df: pd.DataFrame, clock: pd.DataFrame) -> pd.Series:
    """Seconds of play elapsed (sum of periods) at the time of each event."""
    m = df[["match_id", "period", "minute", "second"]].merge(
        clock[["match_id", "period", "clock_start", "offset"]],
        on=["match_id", "period"], how="left",
    )
    t = m["minute"] * 60 + m["second"] - m["clock_start"] + m["offset"]
    return pd.Series(t.to_numpy(), index=df.index)


@st.cache_data
def player_minutes() -> pd.DataFrame:
    """One row per player: player_id, minutes, matches (matches they played in)."""
    ev = load_events(columns=[
        "match_id", "team_id", "period", "minute", "second", "type",
        "player", "player_id", "tactics", "substitution_replacement",
        "foul_committed_card",
    ])
    clock = _match_clock(ev)
    match_length = clock.groupby("match_id")["duration"].sum()

    # --- starters ---
    starters = []
    for _, r in ev[ev["type"] == "Starting XI"].iterrows():
        lineup = ast.literal_eval(r["tactics"])["lineup"]
        for p in lineup:
            starters.append({"match_id": r["match_id"], "player_id": p["player"]["id"], "start": 0.0})
    starters = pd.DataFrame(starters)

    # --- substitutions ---
    subs = ev[ev["type"] == "Substitution"].copy()
    subs["t"] = _elapsed(subs, clock)

    # incoming player name -> player_id: first within the same match/team, then globally
    match_names = (
        ev[["match_id", "team_id", "player", "player_id"]]
        .dropna().drop_duplicates(["match_id", "team_id", "player"])
    )
    subs = subs.merge(
        match_names.rename(columns={"player": "substitution_replacement", "player_id": "on_id"}),
        on=["match_id", "team_id", "substitution_replacement"], how="left",
    )
    players = load_players()
    unique_names = players.drop_duplicates("player", keep=False).set_index("player")["player_id"]
    subs["on_id"] = subs["on_id"].fillna(subs["substitution_replacement"].map(unique_names))

    subs_on = (
        subs.dropna(subset=["on_id"])
        .rename(columns={"on_id": "pid", "t": "start"})[["match_id", "pid", "start"]]
        .rename(columns={"pid": "player_id"})
    )
    subs_off = subs[["match_id", "player_id", "t"]].rename(columns={"t": "end"})

    # --- red cards ---
    reds = ev[ev["foul_committed_card"].isin(["Red Card", "Second Yellow"])].copy()
    reds["end"] = _elapsed(reds, clock)
    reds = reds[["match_id", "player_id", "end"]]

    # --- time on the pitch ---
    on_pitch = pd.concat([starters, subs_on], ignore_index=True)
    on_pitch["player_id"] = on_pitch["player_id"].astype(int)
    on_pitch = on_pitch.groupby(["match_id", "player_id"], as_index=False)["start"].min()

    ends = pd.concat([subs_off, reds], ignore_index=True).dropna(subset=["player_id"])
    ends["player_id"] = ends["player_id"].astype(int)
    ends = ends.groupby(["match_id", "player_id"], as_index=False)["end"].min()

    on_pitch = on_pitch.merge(ends, on=["match_id", "player_id"], how="left")
    on_pitch["end"] = on_pitch["end"].fillna(on_pitch["match_id"].map(match_length))
    on_pitch["minutes"] = ((on_pitch["end"] - on_pitch["start"]) / 60).clip(lower=0)

    return (
        on_pitch.groupby("player_id")
        .agg(minutes=("minutes", "sum"), matches=("match_id", "nunique"))
        .reset_index()
    )
