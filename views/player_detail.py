import streamlit as st

from src.loaders import load_players
from src.player_aggregation import (
    player_full_stats, player_radar_data, player_heatmap_data,
)
from src.viz import plot_radar, plot_heatmap

st.title("👤 Perfil de Jogador")

jogadores = load_players().dropna(subset=["player"]).sort_values("player")
nomes = dict(zip(jogadores["player_id"].astype(int), jogadores["player"]))
ids = list(nomes.keys())

# Jogador inicial: 1) ?player_id=... no URL (link da tabela de rankings),
# 2) último escolhido nesta sessão, 3) o primeiro da lista
valor_pedido = st.query_params.get("player_id", st.session_state.get("selected_player_id", ids[0]))
try:
    atual = int(float(valor_pedido))  # float() aceita também "31015.0"
except (TypeError, ValueError):
    st.warning(f"player_id inválido no URL: {valor_pedido!r} — a mostrar o primeiro da lista.")
    atual = ids[0]

if atual not in ids:
    st.warning(
        f"O jogador com id {atual} não existe em dim_jogadores — "
        "a mostrar o primeiro da lista."
    )

player_id = st.selectbox(
    "Escolhe um jogador",
    options=ids,
    index=ids.index(atual) if atual in ids else 0,
    format_func=lambda i: nomes[i],
)
st.session_state["selected_player_id"] = player_id

# mantém o URL partilhável e em sincronia (e remove o parâmetro auxiliar "player")
if dict(st.query_params) != {"player_id": str(player_id)}:
    st.query_params.from_dict({"player_id": str(player_id)})
nome_sel = nomes[player_id]

stats = player_full_stats()
row = stats[stats["player_id"] == player_id]

if row.empty:
    st.warning("Sem dados suficientes para este jogador.")
    st.stop()

row = row.iloc[0]

# --- KPIs ---
col1, col2, col3, col4, col5 = st.columns(5)
col1.metric("Golos", int(row["golos"]))
col2.metric("xG", round(row["xg"], 2))
col3.metric("Assistências", int(row["assistencias"]))
col4.metric("Duelos Ganhos", int(row["duelos_ganhos"]))
col5.metric("Interceções", int(row["intercecoes"]))

st.divider()

col_radar, col_heatmap = st.columns(2)

# --- Radar chart ---
with col_radar:
    st.subheader("Perfil (percentil vs. liga)")
    radar_data = player_radar_data(player_id)
    if radar_data is not None:
        fig_radar = plot_radar(radar_data, title=nome_sel)
        st.plotly_chart(fig_radar, use_container_width=True)
        st.caption(
            "Percentil calculado entre jogadores com um volume mínimo de "
            "eventos (proxy para minutos jogados, já que não há dados de "
            "lineups/minutagem exatos)."
        )
    else:
        st.info("Jogador com poucos eventos registados — sem percentil fiável.")

# --- Heatmap ---
with col_heatmap:
    st.subheader("Mapa de Calor")
    tipo_evento = st.selectbox(
        "Tipo de evento",
        options=["Todos", "Pass", "Shot", "Carry", "Duel", "Pressure"],
        key="heatmap_tipo",
    )
    event_type = None if tipo_evento == "Todos" else tipo_evento
    heatmap_data = player_heatmap_data(player_id, event_type=event_type)

    if len(heatmap_data) > 5:
        fig_heatmap = plot_heatmap(heatmap_data, title=f"{nome_sel} — {tipo_evento}")
        st.plotly_chart(fig_heatmap, use_container_width=True)
    else:
        st.info("Dados insuficientes para desenhar o mapa de calor.")

st.divider()

st.subheader("Estatísticas completas")
st.dataframe(row.to_frame().T, use_container_width=True, hide_index=True)