"""anyplot.ai
map-route-path: Route Path Map
Library: plotly 6.7.0 | Python 3.13.13
Quality: pending | Updated: 2026-05-21
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: position 1 = start, position 2 = end, position 3 = checkpoints
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for marks (time along the route)
SEQ_MARKS = (
    [[0.0, "#009E73"], [0.687, "#024582"], [1.0, "#351E45"]]
    if THEME == "light"
    else [[0.0, "#6F7E20"], [0.21, "#009E73"], [1.0, "#CDD9FF"]]
)

# Constants
CHECKPOINT_EVERY = 75  # a checkpoint marker every this many waypoints

# Columns: set these to your table's column names
LAT = "lat"  # role: lat
LON = "lon"  # role: lon
SEQUENCE = "sequence"  # role: sequence
TIMESTAMP = "timestamp"  # role: timestamp

# Data: replace this block with your own table, for example df = pd.read_csv("track.csv")
# Synthetic Appalachian Trail section through Great Smoky Mountains, Tennessee
rng = np.random.default_rng(42)
n_points = 300
t = np.linspace(0, 1, n_points)
lat_drift = 0.15 * t + 0.018 * np.sin(12 * np.pi * t) + 0.009 * np.sin(5 * np.pi * t)
lon_drift = 0.20 * t + 0.022 * np.sin(8 * np.pi * t) + 0.012 * np.cos(4 * np.pi * t)
df = pd.DataFrame(
    {
        LAT: 35.6127 + lat_drift + np.cumsum(rng.standard_normal(n_points) * 0.0002),
        LON: -83.4254 + lon_drift + np.cumsum(rng.standard_normal(n_points) * 0.0002),
        SEQUENCE: np.arange(n_points),
        TIMESTAMP: pd.date_range("2024-09-14 07:30", periods=n_points, freq="72s"),
    }
)

# Plot: reads only df and the constants above
df = df.sort_values(SEQUENCE).reset_index(drop=True)
first, last = df.iloc[0], df.iloc[-1]
hover_times = df[TIMESTAMP].dt.strftime("%H:%M")
tick_idx = np.linspace(0, len(df) - 1, 5).round().astype(int)

fig = go.Figure()

# Thin route line for path connectivity
fig.add_trace(
    go.Scattermap(
        lat=df[LAT],
        lon=df[LON],
        mode="lines",
        line={"width": 2, "color": INK_SOFT},
        opacity=0.5,
        hoverinfo="skip",
        showlegend=False,
    )
)

# Route markers colored by time along the path; the colorbar names the variable
fig.add_trace(
    go.Scattermap(
        lat=df[LAT],
        lon=df[LON],
        mode="markers",
        marker={
            "size": 6,
            "color": df.index,
            "colorscale": SEQ_MARKS,
            "showscale": True,
            "colorbar": {
                "title": {"text": "Time", "font": {"size": 11, "color": INK}},
                "tickvals": tick_idx,
                "ticktext": hover_times.iloc[tick_idx],
                "tickfont": {"size": 10, "color": INK_SOFT},
                "bgcolor": ELEVATED_BG,
                "bordercolor": INK_SOFT,
                "borderwidth": 1,
                "len": 0.5,
                "thickness": 15,
            },
        },
        hovertemplate="<b>%{text}</b><br>Lat: %{lat:.4f}<br>Lon: %{lon:.4f}<extra></extra>",
        text=hover_times,
        showlegend=False,
    )
)

# Start marker: Imprint position 1; label sits on the side away from the route
fig.add_trace(
    go.Scattermap(
        lat=[first[LAT]],
        lon=[first[LON]],
        mode="markers+text",
        marker={"size": 18, "color": IMPRINT_PALETTE[0]},
        text=["Start"],
        textposition="bottom left",
        textfont={"size": 13, "color": INK},
        name="Start (Newfound Gap)",
        hovertemplate="<b>Start — Newfound Gap</b><br>Lat: %{lat:.4f}<br>Lon: %{lon:.4f}"
        f"<br>Time: {hover_times.iloc[0]}<extra></extra>",
    )
)

# End marker: Imprint position 2
fig.add_trace(
    go.Scattermap(
        lat=[last[LAT]],
        lon=[last[LON]],
        mode="markers+text",
        marker={"size": 18, "color": IMPRINT_PALETTE[1]},
        text=["End"],
        textposition="top center",
        textfont={"size": 13, "color": INK},
        name="End",
        hovertemplate="<b>End</b><br>Lat: %{lat:.4f}<br>Lon: %{lon:.4f}"
        f"<br>Time: {hover_times.iloc[-1]}<extra></extra>",
    )
)

# Checkpoints at regular intervals: Imprint position 3
waypoints = df.iloc[CHECKPOINT_EVERY::CHECKPOINT_EVERY]
fig.add_trace(
    go.Scattermap(
        lat=waypoints[LAT],
        lon=waypoints[LON],
        mode="markers",
        marker={"size": 10, "color": IMPRINT_PALETTE[2], "opacity": 0.9},
        name="Checkpoints",
        hovertemplate="<b>Checkpoint at %{text}</b><br>Lat: %{lat:.4f}<br>Lon: %{lon:.4f}<extra></extra>",
        text=hover_times.loc[waypoints.index],
    )
)

# Dark tiles on the dark theme keep the basemap coherent with the chrome
map_style = "carto-darkmatter" if THEME == "dark" else "open-street-map"

fig.update_layout(
    autosize=False,
    title={
        "text": "map-route-path · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    map={"style": map_style, "center": {"lat": df[LAT].mean(), "lon": df[LON].mean()}, "zoom": 10},
    paper_bgcolor=PAGE_BG,
    font={"color": INK},
    margin={"l": 20, "r": 90, "t": 60, "b": 20},
    legend={
        "x": 0.01,
        "y": 0.99,
        "xanchor": "left",
        "yanchor": "top",
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "font": {"size": 12, "color": INK_SOFT},
    },
)

fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn", full_html=True)
