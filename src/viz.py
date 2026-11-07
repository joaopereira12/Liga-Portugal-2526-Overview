"""
src/viz.py

Reusable plotting functions. They take ready-made DataFrames
(from src/player_aggregation.py) and return Plotly figures.
"""

import plotly.graph_objects as go

# Pitch dimensions in the StatsBomb coordinate system (120 x 80)
PITCH_LENGTH = 120
PITCH_WIDTH = 80


def draw_pitch(fig: go.Figure) -> go.Figure:
    """Draw football pitch markings (StatsBomb 120x80) on a Plotly figure."""
    shapes = [
        # outline
        dict(type="rect", x0=0, y0=0, x1=PITCH_LENGTH, y1=PITCH_WIDTH, line=dict(color="white")),
        # halfway line
        dict(type="line", x0=60, y0=0, x1=60, y1=PITCH_WIDTH, line=dict(color="white")),
        # centre circle
        dict(type="circle", x0=50, y0=30, x1=70, y1=50, line=dict(color="white")),
        # left penalty area
        dict(type="rect", x0=0, y0=18, x1=18, y1=62, line=dict(color="white")),
        # right penalty area
        dict(type="rect", x0=102, y0=18, x1=120, y1=62, line=dict(color="white")),
        # left six-yard box
        dict(type="rect", x0=0, y0=30, x1=6, y1=50, line=dict(color="white")),
        # right six-yard box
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


def plot_heatmap(df, title: str = "Heatmap") -> go.Figure:
    """
    Density heatmap over the pitch, from a DataFrame with
    location_x, location_y columns (see player_heatmap_data).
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


def plot_radar(data, title: str = "Player Profile") -> go.Figure:
    """
    Percentile radar chart. `data` is the DataFrame from player_radar_data()
    (columns: metric, value, percentile).
    """
    categories = data["metric"].tolist()
    values = data["percentile"].tolist()
    # close the polygon by repeating the first point
    categories_closed = categories + [categories[0]]
    values_closed = values + [values[0]]

    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(
        r=values_closed,
        theta=categories_closed,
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


def plot_radar_comparison(data, title: str = "Player Comparison") -> go.Figure:
    """
    Radar chart with several players overlaid.
    `data` is the DataFrame from compare_players_radar() (columns: player, metric, percentile).
    """
    fig = go.Figure()

    for player_name in data["player"].unique():
        subset = data[data["player"] == player_name]
        categories = subset["metric"].tolist()
        values = subset["percentile"].tolist()
        categories_closed = categories + [categories[0]]
        values_closed = values + [values[0]]

        fig.add_trace(go.Scatterpolar(
            r=values_closed,
            theta=categories_closed,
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
    """Horizontal bar chart for rankings (e.g. top 15 scorers)."""
    subset = df.nlargest(top_n, x_col).sort_values(x_col)
    fig = go.Figure(go.Bar(
        x=subset[x_col],
        y=subset[y_col],
        orientation="h",
    ))
    fig.update_layout(title=title, height=max(400, top_n * 25), margin=dict(l=10, r=10, t=40, b=10))
    return fig
