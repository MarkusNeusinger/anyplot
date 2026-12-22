"""anyplot.ai
map-route-path: Route Path Map
Library: plotly 7.1.0 | Python 3.14.11
Quality: pending | Updated: 2026-12-22
"""

import os
import sys


# Remove this script's directory from sys.path so 'plotly' resolves to the
# installed package, not this file (which shares the name).
_here = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p) != _here]

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import plotly.graph_objects as go  # noqa: E402


THEME = os.getenv("ANYPLOT_THEME", "light")

PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: position 1 = start, position 2 = end, position 3 = checkpoints
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for marks (colored points on the map), per theme
SEQ_MARKS = (
    [[0.0, "#009E73"], [0.687, "#024582"], [1.0, "#351E45"]]
    if THEME == "light"
    else [[0.0, "#6F7E20"], [0.21, "#009E73"], [1.0, "#CDD9FF"]]
)

# Constants
CHECKPOINT_MINUTES = 90  # a checkpoint marker every 90 minutes of the walk
# USGS The National Map topo tiles (public, keyless); row before column in the template
TILES = "https://basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer/tile/{z}/{y}/{x}"

# Columns: set these to your table's column names
LAT = "Latitude"  # role: lat
LON = "Longitude"  # role: lon
SEQUENCE = "Sequence"  # role: sequence
TIMESTAMP = "Time"  # role: timestamp

# Data: replace this block with your own table, for example df = pd.read_csv("track.csv")
# Hiking track from Newfound Gap, Great Smoky Mountains (Tennessee), one fix every 72 s
np.random.seed(42)
n_points = 301
t = np.linspace(0, 1, n_points)

# The track winds northeast with undulations typical of ridge trails
# (about 23 km in 6 h, a hiking pace of roughly 3.8 km/h)
lat_drift = 0.07 * t + 0.012 * np.sin(6 * np.pi * t) + 0.006 * np.sin(3 * np.pi * t)
lon_drift = 0.09 * t + 0.014 * np.sin(4 * np.pi * t) + 0.007 * np.cos(2 * np.pi * t)

df = pd.DataFrame(
    {
        LAT: 35.6127 + lat_drift + np.cumsum(np.random.randn(n_points) * 0.0001),
        LON: -83.4254 + lon_drift + np.cumsum(np.random.randn(n_points) * 0.0001),
        SEQUENCE: np.arange(n_points),
        TIMESTAMP: pd.date_range("2024-09-14 07:30", periods=n_points, freq="72s"),
    }
)

# Plot: reads only df and the constants above
first, last = df.iloc[0], df.iloc[-1]
elapsed = (df[TIMESTAMP] - first[TIMESTAMP]).dt.total_seconds() / 60  # minutes since the start
clock = df[TIMESTAMP].dt.strftime("%H:%M")

# Colorbar ticks at round clock times: every 90 minutes from the start, ending at the last fix
tick_minutes = np.arange(0, elapsed.max() + 1e-6, CHECKPOINT_MINUTES)
tick_text = (first[TIMESTAMP] + pd.to_timedelta(tick_minutes, unit="min")).strftime("%H:%M")

# Checkpoints: the fixes on the 90-minute marks between start and end
is_checkpoint = (
    (np.isclose(elapsed % CHECKPOINT_MINUTES, 0) | np.isclose(elapsed % CHECKPOINT_MINUTES, CHECKPOINT_MINUTES))
    & (df[SEQUENCE] > df[SEQUENCE].min())
    & (df[SEQUENCE] < df[SEQUENCE].max())
)
checkpoints = df[is_checkpoint]

fig = go.Figure()

# Thin route line keeps the path continuous between the markers
fig.add_trace(
    go.Scattermap(
        lat=df[LAT],
        lon=df[LON],
        mode="lines",
        line={"width": 3, "color": INK_SOFT},
        opacity=0.55,
        hoverinfo="skip",
        showlegend=False,
    )
)

# One marker trace colored by elapsed time; the colorbar names the variable
fig.add_trace(
    go.Scattermap(
        lat=df[LAT],
        lon=df[LON],
        mode="markers",
        marker={
            "size": 6,
            "color": elapsed,
            "colorscale": SEQ_MARKS,
            "showscale": True,
            "colorbar": {
                "title": {"text": "Time", "font": {"size": 12, "color": INK}},
                "tickvals": tick_minutes,
                "ticktext": list(tick_text),
                "tickfont": {"size": 11, "color": INK_SOFT},
                "bgcolor": ELEVATED_BG,
                "bordercolor": INK_SOFT,
                "borderwidth": 1,
                "len": 0.5,
                "thickness": 15,
            },
        },
        text=clock,
        hovertemplate="<b>%{text}</b><br>Lat: %{lat:.4f}<br>Lon: %{lon:.4f}<extra></extra>",
        showlegend=False,
    )
)

# Start marker (Imprint 1); the route leaves to the northeast, so the label sits southwest
fig.add_trace(
    go.Scattermap(
        lat=[first[LAT]],
        lon=[first[LON]],
        mode="markers+text",
        marker={"size": 18, "color": IMPRINT_PALETTE[0]},
        text=["Start"],
        textposition="middle left",
        textfont={"size": 14, "color": INK},
        name="Start (Newfound Gap)",
        hovertemplate=f"<b>Start — Newfound Gap</b><br>Lat: %{{lat:.4f}}<br>Lon: %{{lon:.4f}}<br>Time: {clock.iloc[0]}<extra></extra>",
    )
)

# End marker (Imprint 2), labelled on the side away from the route
fig.add_trace(
    go.Scattermap(
        lat=[last[LAT]],
        lon=[last[LON]],
        mode="markers+text",
        marker={"size": 18, "color": IMPRINT_PALETTE[1]},
        text=["End"],
        textposition="top right",
        textfont={"size": 14, "color": INK},
        name=f"End ({clock.iloc[-1]})",
        hovertemplate=f"<b>End</b><br>Lat: %{{lat:.4f}}<br>Lon: %{{lon:.4f}}<br>Time: {clock.iloc[-1]}<extra></extra>",
    )
)

# Page-colored halo under the checkpoints separates them from the navy middle of the ramp
fig.add_trace(
    go.Scattermap(
        lat=checkpoints[LAT],
        lon=checkpoints[LON],
        mode="markers",
        marker={"size": 20, "color": PAGE_BG},
        hoverinfo="skip",
        showlegend=False,
    )
)

# Checkpoints (Imprint 3)
fig.add_trace(
    go.Scattermap(
        lat=checkpoints[LAT],
        lon=checkpoints[LON],
        mode="markers",
        marker={"size": 14, "color": IMPRINT_PALETTE[2]},
        name="Checkpoints",
        text=checkpoints[TIMESTAMP].dt.strftime("%H:%M"),
        hovertemplate="<b>Checkpoint at %{text}</b><br>Lat: %{lat:.4f}<br>Lon: %{lon:.4f}<extra></extra>",
    )
)

# Basemap: a page-colored base layer with the USGS tiles translucent on top, so the map
# stays quieter than the route and the same tiles work on both themes
FIG_W, FIG_H, MARGIN = 800, 450, {"l": 20, "r": 90, "t": 60, "b": 20}
map_w, map_h = FIG_W - MARGIN["l"] - MARGIN["r"], FIG_H - MARGIN["t"] - MARGIN["b"]


def mercator_y(lat_deg):
    return np.log(np.tan(np.pi / 4 + np.radians(lat_deg) / 2))


# Center and zoom that fit the route extent (plotly's `bounds` only limits panning)
span_x = (df[LON].max() - df[LON].min()) / 360  # share of the world width
span_y = (mercator_y(df[LAT].max()) - mercator_y(df[LAT].min())) / (2 * np.pi)
zoom = np.log2(0.8 * min(map_w / (512 * span_x), map_h / (512 * span_y)))
center = {"lat": (df[LAT].max() + df[LAT].min()) / 2, "lon": (df[LON].max() + df[LON].min()) / 2}
world = {"type": "Polygon", "coordinates": [[[-180, -85], [180, -85], [180, 85], [-180, 85], [-180, -85]]]}
tile_opacity = 0.5 if THEME == "light" else 0.35

fig.update_layout(
    autosize=False,
    title={
        "text": "map-route-path · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    map={
        "style": "white-bg",
        "center": center,
        "zoom": zoom,
        "layers": [
            {
                "sourcetype": "geojson",
                "source": world,
                "type": "fill",
                "color": PAGE_BG,
                "opacity": 1,
                "below": "traces",
            },
            {"sourcetype": "raster", "source": [TILES], "type": "raster", "opacity": tile_opacity, "below": "traces"},
        ],
    },
    paper_bgcolor=PAGE_BG,
    font={"color": INK},
    margin=MARGIN,
    legend={
        "x": 0.01,
        "y": 0.99,
        "xanchor": "left",
        "yanchor": "top",
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "font": {"size": 12, "color": INK},
    },
    annotations=[
        {
            "text": "Basemap: USGS The National Map",
            "xref": "paper",
            "yref": "paper",
            "x": 0.99,
            "y": 0.01,
            "xanchor": "right",
            "yanchor": "bottom",
            "showarrow": False,
            "font": {"size": 10, "color": INK_SOFT},
            "bgcolor": ELEVATED_BG,
        }
    ],
)

fig.write_image(f"plot-{THEME}.png", width=FIG_W, height=FIG_H, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn", full_html=True)
