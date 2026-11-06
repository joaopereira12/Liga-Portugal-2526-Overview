"""
views/compare.py

Comparação entre 2-4 jogadores: tabela lado a lado + radar chart sobreposto.
"""

import streamlit as st

from src.loaders import load_players
from src.player_aggregation import compare_players_stats, compare_players_radar
from src.viz import plot_radar_comparison

st.title("🆚 Comparação de Jogadores")

jogadores = load_players().dropna(subset=["player"]).sort_values("player")

nomes_sel = st.multiselect(
    "Escolhe entre 2 e 4 jogadores",
    options=jogadores["player"].tolist(),
    max_selections=4,
)

if len(nomes_sel) < 2:
    st.info("Escolhe pelo menos 2 jogadores para comparar.")
    st.stop()

player_ids = jogadores.loc[jogadores["player"].isin(nomes_sel), "player_id"].astype(int).tolist()

st.subheader("Tabela comparativa")
comp_stats = compare_players_stats(player_ids)
st.dataframe(
    comp_stats[[
        "player", "position", "golos", "xg", "assistencias", "passes_chave",
        "pct_passe_certo", "dribles_certos", "duelos_ganhos",
        "intercecoes", "clearances",
    ]].set_index("player").T,
    use_container_width=True,
)

st.subheader("Radar de percentis")
radar_data = compare_players_radar(player_ids)
if not radar_data.empty:
    fig = plot_radar_comparison(radar_data, title="Comparação")
    st.plotly_chart(fig, use_container_width=True)
else:
    st.info("Um ou mais jogadores não têm eventos suficientes para calcular percentis.")