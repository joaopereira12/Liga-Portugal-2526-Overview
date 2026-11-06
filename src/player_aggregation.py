"""
src/player_aggregations.py
 
Todas as funções de dados para as 3 páginas de jogadores:
- players.py        (rankings)
- player_detail.py  (perfil individual: métricas, radar, heatmap)
- compare.py         (comparação entre jogadores)
"""
 
import pandas as pd
import streamlit as st
 
from src.loaders import (
    load_events, load_passes, load_shots, load_duels, load_dribbles,
    load_defensive_actions, load_players,
)
 
# Valores de duel_outcome que contam como duelo ganho (nomenclatura StatsBomb).
# Confirma no teu dataset com: df["duel_outcome"].value_counts()
DUEL_WON = ["Won", "Success", "Success In Play", "Success Out"]
 
 
# ---------------------------------------------------------------------------
# Stats gerais por jogador — usada em rankings, perfil e comparação
# ---------------------------------------------------------------------------
 
def _count_events(df: pd.DataFrame, event_type: str, name: str) -> pd.DataFrame:
    """Nº de eventos de um tipo por jogador, como DataFrame de 1 coluna (player_id no índice)."""
    return (
        df[df["type"] == event_type]
        .groupby("player_id").size().rename(name).to_frame()
    )
 
 
@st.cache_data
def player_full_stats() -> pd.DataFrame:
    """
    Uma linha por jogador, com todas as métricas usadas nas 3 páginas.
    Junta remates, passes, duelos, dribles e ações defensivas.
    """
    shots = load_shots()
    passes = load_passes()
    duels = load_duels()
    dribbles = load_dribbles()
    defensive = load_defensive_actions()
 
    # só a coluna player_id: lê-se muito menos do disco
    n_eventos = (
        load_events(columns=["player_id"])
        .groupby("player_id").size().rename("total_eventos")
    )
 
    shots_agg = shots.groupby("player_id").agg(
        remates=("type", "count"),
        golos=("shot_outcome", lambda s: (s == "Goal").sum()),
        xg=("shot_statsbomb_xg", "sum"),
    )
 
    passes_agg = passes.groupby("player_id").agg(
        passes=("type", "count"),
        passes_certos=("pass_outcome", lambda s: s.isna().sum()),  # NaN = passe certo
        assistencias=("pass_goal_assist", "sum"),
        passes_chave=("pass_shot_assist", "sum"),
        cruzamentos=("pass_cross", "sum"),
    )
    passes_agg["pct_passe_certo"] = (
        passes_agg["passes_certos"] / passes_agg["passes"] * 100
    ).round(1)
 
    duels_agg = duels.groupby("player_id").agg(
        duelos=("type", "count"),
        duelos_ganhos=("duel_outcome", lambda s: s.isin(DUEL_WON).sum()),
    )
 
    dribbles_agg = dribbles.groupby("player_id").agg(
        dribles=("type", "count"),
        dribles_certos=("dribble_outcome", lambda s: (s == "Complete").sum()),
    )
 
    stats = (
        n_eventos.to_frame()
        .join(shots_agg, how="left")
        .join(passes_agg, how="left")
        .join(duels_agg, how="left")
        .join(dribbles_agg, how="left")
        .join(_count_events(defensive, "Interception", "intercecoes"), how="left")
        .join(_count_events(defensive, "Clearance", "clearances"), how="left")
        .join(_count_events(defensive, "Foul Committed", "faltas_cometidas"), how="left")
        .join(_count_events(defensive, "Foul Won", "faltas_sofridas"), how="left")
        .fillna(0)
        .reset_index()
    )
 
    stats = stats.merge(load_players(), on="player_id", how="left")
    return stats
 
 
# ---------------------------------------------------------------------------
# Percentis — para o radar chart (perfil individual vs. resto da liga)
# ---------------------------------------------------------------------------
 
RADAR_METRICS = [
    "golos", "xg", "assistencias", "passes_chave", "pct_passe_certo",
    "dribles_certos", "duelos_ganhos", "intercecoes", "clearances",
]
 
 
@st.cache_data
def player_percentiles(min_eventos: int = 300) -> pd.DataFrame:
    """
    Percentil (0-100) de cada métrica, calculado entre jogadores com pelo
    menos `min_eventos` eventos totais (filtra suplentes com poucos minutos,
    já que não temos minutos jogados exatos sem o dataset de lineups).
    """
    stats = player_full_stats()
    stats = stats[stats["total_eventos"] >= min_eventos].copy()
 
    for col in RADAR_METRICS:
        stats[f"{col}_pct"] = stats[col].rank(pct=True) * 100
 
    return stats
 
 
@st.cache_data
def player_radar_data(player_id: int, min_eventos: int = 300) -> pd.DataFrame | None:
    """Métricas (valor + percentil) de 1 jogador, prontas para o radar."""
    perc = player_percentiles(min_eventos=min_eventos)
    row = perc[perc["player_id"] == player_id]
    if row.empty:
        return None
 
    row = row.iloc[0]
    return pd.DataFrame({
        "metrica": RADAR_METRICS,
        "valor": [row[m] for m in RADAR_METRICS],
        "percentil": [row[f"{m}_pct"] for m in RADAR_METRICS],
    })
 
 
# ---------------------------------------------------------------------------
# Heatmap — localização de todos os eventos de um jogador (ou por tipo)
# ---------------------------------------------------------------------------
 
@st.cache_data
def player_heatmap_data(player_id: int, event_type: str | None = None) -> pd.DataFrame:
    """
    Localização (x, y) de eventos de um jogador, para desenhar um heatmap
    sobre o campo. event_type=None usa todos os eventos com localização.
    """
    df = load_events(columns=["player_id", "type", "location_x", "location_y"])
    df = df[df["player_id"] == player_id]
    if event_type is not None:
        df = df[df["type"] == event_type]
    return df.dropna(subset=["location_x", "location_y"])[["location_x", "location_y", "type"]]
 
 
# ---------------------------------------------------------------------------
# Comparação entre jogadores
# ---------------------------------------------------------------------------
 
@st.cache_data
def compare_players_stats(player_ids: list[int]) -> pd.DataFrame:
    stats = player_full_stats()
    return stats[stats["player_id"].isin(player_ids)]
 
 
@st.cache_data
def compare_players_radar(player_ids: list[int], min_eventos: int = 300) -> pd.DataFrame:
    """Percentis de vários jogadores, em formato longo — pronto para overlay no radar."""
    perc = player_percentiles(min_eventos=min_eventos)
    perc = perc[perc["player_id"].isin(player_ids)]
 
    rows = []
    for _, row in perc.iterrows():
        for m in RADAR_METRICS:
            rows.append({
                "player": row["player"],
                "metrica": m,
                "percentil": row[f"{m}_pct"],
                "valor": row[m],
            })
    return pd.DataFrame(rows)

