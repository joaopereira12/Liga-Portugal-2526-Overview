"""
views/players.py

Página de rankings: estatísticas gerais de todos os jogadores,
com rankings de golos, interceções, assistências, etc.
"""

import streamlit as st

from src.loaders import load_teams
from src.player_aggregation import player_full_stats
from src.viz import plot_ranking_bar

st.title("⚽ Jogadores — Estatísticas Gerais")

stats = player_full_stats()

filtros = st.session_state.get("filtros", {})
if filtros.get("equipas"):
    equipas = load_teams()
    team_ids_sel = equipas[equipas["nome"].isin(filtros["equipas"])]["team_id"]
    stats = stats[stats["team_id"].isin(team_ids_sel)]

st.subheader("Tabela completa")
st.caption("Clica no nome de um jogador para abrir o perfil.")

COLUNAS_VISIVEIS = [
    "player", "position", "golos", "xg", "assistencias", "passes_chave",
    "pct_passe_certo", "dribles_certos", "duelos_ganhos",
    "intercecoes", "clearances", "faltas_cometidas",
]

# player_id fica na tabela (para sabermos que jogador foi clicado) mas escondido
# com column_order. O reset_index garante que a posição da linha = .iloc.
tabela = stats.sort_values("golos", ascending=False).reset_index(drop=True)

evento = st.dataframe(
    tabela,
    width="stretch",
    hide_index=True,
    column_order=COLUNAS_VISIVEIS,
    column_config={
        "player": st.column_config.TextColumn("Jogador"),
        "position": "Posição",
        "golos": "Golos",
        "xg": st.column_config.NumberColumn("xG", format="%.2f"),
        "assistencias": "Assist.",
        "passes_chave": "Passes-chave",
        "pct_passe_certo": st.column_config.NumberColumn("% Passe", format="%.1f"),
        "dribles_certos": "Dribles",
        "duelos_ganhos": "Duelos ganhos",
        "intercecoes": "Interceções",
        "clearances": "Clearances",
        "faltas_cometidas": "Faltas",
    },
    on_select="rerun",
    selection_mode="single-cell",  # clicar numa célula, sem coluna de checkboxes
    key="tabela_jogadores",
)

# Só reage a cliques na coluna do nome; cliques noutras colunas são ignorados.
celulas = evento.selection.cells
if celulas:
    linha, coluna = celulas[0]
    if coluna == "player":
        st.session_state["selected_player_id"] = int(tabela.iloc[linha]["player_id"])
        st.switch_page("views/player_detail.py")

st.divider()
st.subheader("Rankings")

col1, col2 = st.columns(2)

with col1:
    metrica = st.selectbox(
        "Métrica",
        options=["golos", "xg", "assistencias", "passes_chave",
                 "dribles_certos", "duelos_ganhos", "intercecoes", "clearances"],
        format_func=lambda x: {
            "golos": "Golos", "xg": "xG", "assistencias": "Assistências",
            "passes_chave": "Passes-chave", "dribles_certos": "Dribles Certos",
            "duelos_ganhos": "Duelos Ganhos", "intercecoes": "Interceções",
            "clearances": "Clearances",
        }[x],
    )
with col2:
    top_n = st.slider("Top N", min_value=5, max_value=30, value=15)

fig = plot_ranking_bar(stats, x_col=metrica, y_col="player", title=f"Top {top_n} — {metrica}", top_n=top_n)
st.plotly_chart(fig, use_container_width=True)