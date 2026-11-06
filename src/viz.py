"""
src/viz.py

Funções de plotting reutilizáveis. Recebem DataFrames já prontos
(de src/player_aggregation.py) e devolvem figuras Plotly.
"""

import plotly.graph_objects as go

# Dimensões do campo no sistema de coordenadas StatsBomb (120 x 80)
PITCH_LENGTH = 120
PITCH_WIDTH = 80


def draw_pitch(fig: go.Figure) -> go.Figure:
    """Desenha as linhas de um campo de futebol (StatsBomb 120x80) numa figura Plotly."""
    shapes = [
        # contorno
        dict(type="rect", x0=0, y0=0, x1=PITCH_LENGTH, y1=PITCH_WIDTH, line=dict(color="white")),
        # linha do meio-campo
        dict(type="line", x0=60, y0=0, x1=60, y1=PITCH_WIDTH, line=dict(color="white")),
        # círculo central
        dict(type="circle", x0=50, y0=30, x1=70, y1=50, line=dict(color="white")),
        # grande área esquerda
        dict(type="rect", x0=0, y0=18, x1=18, y1=62, line=dict(color="white")),
        # grande área direita
        dict(type="rect", x0=102, y0=18, x1=120, y1=62, line=dict(color="white")),
        # pequena área esquerda
        dict(type="rect", x0=0, y0=30, x1=6, y1=50, line=dict(color="white")),
        # pequena área direita
        dict(type="rect", x0=114, y0=30, x1=120, y1=50, line=dict(color="white")),
    ]
    fig.update_layout(shapes=shapes)
    fig.update_xaxes(range=[-2, PITCH_LENGTH + 2], showgrid=False, zeroline=False, visible=False)
    fig.update_yaxes(range=[-2, PITCH_WIDTH + 2], showgrid=False, zeroline=False, visible=False,
                      scaleanchor="x", scaleratio=1)
    fig.update_layout(
        plot_bgcolor="#1a5e1a",
        paper_bgcolor="#1a5e1a",
        margin=dict(l=10, r=10, t=30, b=10),
    )
    return fig


def plot_heatmap(df, title: str = "Mapa de Calor") -> go.Figure:
    """
    Heatmap de densidade sobre o campo, a partir de um DataFrame com
    colunas location_x, location_y (ver player_heatmap_data).
    """
    fig = go.Figure()

    fig.add_trace(go.Histogram2dContour(
        x=df["location_x"],
        y=df["location_y"],
        colorscale="YlOrRd",
        showscale=False,
        contours=dict(coloring="fill"),
        opacity=0.75,
        line=dict(width=0),
    ))

    fig.add_trace(go.Scatter(
        x=df["location_x"], y=df["location_y"],
        mode="markers",
        marker=dict(size=4, color="white", opacity=0.3),
        showlegend=False,
    ))

    fig = draw_pitch(fig)
    fig.update_layout(title=title, height=500)
    return fig


def plot_radar(data, title: str = "Perfil do Jogador") -> go.Figure:
    """
    Radar chart de percentis. `data` é o DataFrame de player_radar_data()
    (colunas: metrica, valor, percentil).
    """
    categorias = data["metrica"].tolist()
    valores = data["percentil"].tolist()
    # fecha o polígono repetindo o primeiro ponto
    categorias_fechado = categorias + [categorias[0]]
    valores_fechado = valores + [valores[0]]

    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(
        r=valores_fechado,
        theta=categorias_fechado,
        fill="toself",
        name=title,
    ))
    fig.update_layout(
        polar=dict(radialaxis=dict(visible=True, range=[0, 100])),
        showlegend=False,
        title=title,
        height=450,
    )
    return fig


def plot_radar_comparison(data, title: str = "Comparação de Jogadores") -> go.Figure:
    """
    Radar chart com vários jogadores sobrepostos.
    `data` é o DataFrame de compare_players_radar() (colunas: player, metrica, percentil).
    """
    fig = go.Figure()

    for player_name in data["player"].unique():
        subset = data[data["player"] == player_name]
        categorias = subset["metrica"].tolist()
        valores = subset["percentil"].tolist()
        categorias_fechado = categorias + [categorias[0]]
        valores_fechado = valores + [valores[0]]

        fig.add_trace(go.Scatterpolar(
            r=valores_fechado,
            theta=categorias_fechado,
            fill="toself",
            name=player_name,
            opacity=0.6,
        ))

    fig.update_layout(
        polar=dict(radialaxis=dict(visible=True, range=[0, 100])),
        showlegend=True,
        title=title,
        height=500,
    )
    return fig


def plot_ranking_bar(df, x_col: str, y_col: str = "player", title: str = "", top_n: int = 15) -> go.Figure:
    """Bar chart horizontal para rankings (ex: top 15 goleadores)."""
    subset = df.nlargest(top_n, x_col).sort_values(x_col)
    fig = go.Figure(go.Bar(
        x=subset[x_col],
        y=subset[y_col],
        orientation="h",
    ))
    fig.update_layout(title=title, height=max(400, top_n * 25), margin=dict(l=10, r=10, t=40, b=10))
    return fig