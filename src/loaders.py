from pathlib import Path
import pandas as pd
import streamlit as st

DATA_DIR = Path("data/processed")


@st.cache_data
def load_games() -> pd.DataFrame:
    return pd.read_parquet(DATA_DIR / "dim_jogos.parquet")


@st.cache_data
def load_players() -> pd.DataFrame:
    return pd.read_parquet(DATA_DIR / "dim_jogadores.parquet")


@st.cache_data
def load_teams() -> pd.DataFrame:
    return pd.read_parquet(DATA_DIR / "dim_equipas.parquet")


'''
['attacking_direction', 'clearance_aerial_won', 'clearance_body_part', 'counterpress', 'dribble_outcome', 'duel_outcome', 'duel_type', 'duration', 'foul_committed_card', 'foul_committed_penalty', 'foul_committed_type', 'foul_won_defensive', 'foul_won_penalty', 'goalkeeper_body_part', 'goalkeeper_outcome', 'goalkeeper_position', 'goalkeeper_technique', 'goalkeeper_type', 'interception_outcome', 'is_controlled_possession', 'is_transition', 'match_id', 'minute', 'obv_against_after', 'obv_against_before', 'obv_against_net', 'obv_for_after', 'obv_for_before', 'obv_for_net', 'obv_total_net', 'out', 'pass_aerial_won', 'pass_angle', 'pass_assisted_shot_id', 'pass_body_part', 'pass_cross', 'pass_goal_assist', 'pass_height', 'pass_length', 'pass_outcome', 'pass_recipient', 'pass_recipient_id', 'pass_shot_assist', 'pass_switch', 'pass_technique', 'pass_through_ball', 'pass_type', 'period', 'play_pattern', 'player', 'player_id', 'position', 'possession', 'possession_team', 'possession_team_id', 'second', 'set_piece_phase', 'shot_aerial_won', 'shot_body_part', 'shot_first_time', 'shot_follows_dribble', 'shot_key_pass_id', 'shot_outcome', 'shot_shot_shot_assist', 'shot_statsbomb_xg', 'shot_technique', 'shot_type', 'substitution_outcome', 'substitution_replacement', 'tactics', 'team', 'team_id', 'timestamp', 'type', 'under_pressure', 'foul_committed_offensive', 'shot_one_on_one', 'shot_open_goal', 'clearance_other', 'location_x', 'location_y', 'pass_end_location_x', 'pass_end_location_y', 'shot_end_location_x', 'shot_end_location_y', 'carry_end_location_x', 'carry_end_location_y', 'goalkeeper_end_location_x', 'goalkeeper_end_location_y']
'''

# Colunas comuns a todas as listas. Inclui player e player_id, e "type",
# que é necessário para filtrar cada tipo de evento nas funções load_*.
COLS_BASE = [
    "player", "player_id", "type",
    "match_id", "team_id", "period", "minute", "second",
    "position", "location_x", "location_y",
    "under_pressure", "play_pattern", "possession",
    "obv_total_net",
]

COLS_SHOT = COLS_BASE + [
    "shot_outcome", "shot_statsbomb_xg", "shot_body_part", "shot_technique",
    "shot_type", "shot_first_time", "shot_follows_dribble", "shot_one_on_one",
    "shot_open_goal", "shot_aerial_won", "shot_key_pass_id", "shot_shot_shot_assist",
    "shot_end_location_x", "shot_end_location_y",
    "obv_for_net",
]

COLS_PASS = COLS_BASE + [
    "pass_outcome", "pass_body_part", "pass_height", "pass_technique", "pass_type",
    "pass_length", "pass_angle", "pass_cross", "pass_through_ball", "pass_switch",
    "pass_aerial_won", "pass_goal_assist", "pass_shot_assist", "pass_assisted_shot_id",
    "pass_recipient", "pass_recipient_id",
    "pass_end_location_x", "pass_end_location_y",
    "obv_for_net",
]

COLS_DRIBBLES = COLS_BASE + [
    "dribble_outcome",
    "obv_for_net",
]

# Usada por load_duels e pelas restantes ações defensivas
# (interceções, clearances, faltas)
COLS_DEFENSIVE = COLS_BASE + [
    "duel_outcome", "duel_type",
    "interception_outcome",
    "clearance_aerial_won", "clearance_body_part", "clearance_other",
    "foul_committed_type", "foul_committed_card", "foul_committed_penalty",
    "foul_committed_offensive", "foul_won_defensive", "foul_won_penalty",
    "counterpress",
    "obv_against_net",
]


@st.cache_data
def load_events(columns: list[str] | None = None) -> pd.DataFrame:
    return pd.read_parquet(DATA_DIR / "events_filtrados.parquet", columns=columns)


@st.cache_data
def load_shots() -> pd.DataFrame:
    df = load_events(columns=COLS_SHOT)
    return df[df["type"] == "Shot"]


@st.cache_data
def load_passes() -> pd.DataFrame:
    df = load_events(columns=COLS_PASS)
    return df[df["type"] == "Pass"]


@st.cache_data
def load_duels() -> pd.DataFrame:
    df = load_events(columns=COLS_DEFENSIVE)
    return df[df["type"] == "Duel"]


@st.cache_data
def load_dribbles() -> pd.DataFrame:
    df = load_events(columns=COLS_DRIBBLES)
    return df[df["type"] == "Dribble"]


@st.cache_data
def load_defensive_actions() -> pd.DataFrame:
    """Interceções, clearances e faltas (os duelos vêm de load_duels)."""
    df = load_events(columns=COLS_DEFENSIVE)
    return df[df["type"].isin(["Interception", "Clearance", "Foul Committed", "Foul Won"])]