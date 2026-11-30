"""anyplot.ai
heatmap-stripes-climate: Climate Warming Stripes
Library: plotly 6.7.0 | Python 3.13.13
Quality: pending | Updated: 2026-06-02
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: diverging ends for the stripes (blue = cold, red = warm)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
COLD, WARM = IMPRINT_PALETTE[2], IMPRINT_PALETTE[4]

# Constants
STRONG_ANOMALY = 0.3  # |anomaly| above this (°C) counts as strong in the hover label
MARKER_EVERY = 50  # a faint orientation line at every multiple of this year
DECADE_COLOR = "rgba(255,255,255,0.30)" if THEME == "light" else "rgba(255,255,255,0.22)"

# Columns: set these to your table's column names
YEAR = "Year"  # role: year
ANOMALY = "Temperature anomaly (°C)"  # role: anomaly

# Data: replace this block with your own table, for example df = pd.read_csv("anomalies.csv")
np.random.seed(42)
years = np.arange(1850, 2025)
volcanic_events = {1883: -0.25, 1912: -0.15, 1942: -0.20, 1991: -0.15}
volcanic_dips = np.array([volcanic_events.get(int(y), 0.0) for y in years])
df = pd.DataFrame(
    {YEAR: years, ANOMALY: np.linspace(-0.35, 0.85, len(years)) + np.random.normal(0, 0.12, len(years)) + volcanic_dips}
)

# Plot: reads only df and the constants above
vmax = df[ANOMALY].abs().max()
colorscale = [[0.0, COLD], [0.5, PAGE_BG], [1.0, WARM]]  # midpoint = page, so near-zero years are palest

strength = np.where(df[ANOMALY].abs() > STRONG_ANOMALY, "Strong ", "")
direction = np.where(df[ANOMALY] > 0, "warming", "cooling")
labels = np.char.add(strength.astype(str), direction.astype(str))

fig = go.Figure(
    data=go.Heatmap(
        z=[df[ANOMALY].to_numpy()],
        x=df[YEAR],
        y=[""],
        colorscale=colorscale,
        zmin=-vmax,
        zmax=vmax,
        showscale=False,
        xgap=0,
        ygap=0,
        customdata=[labels],
        hovertemplate="<b>%{x}</b><br>" + ANOMALY + ": %{z:+.2f}<br>%{customdata}<extra></extra>",
    )
)

# Subtle orientation markers, full stripe height
first, last = int(df[YEAR].min()), int(df[YEAR].max())
for marker_year in df.loc[df[YEAR] % MARKER_EVERY == 0, YEAR]:
    fig.add_shape(
        type="line",
        xref="x",
        yref="paper",
        x0=marker_year,
        x1=marker_year,
        y0=0,
        y1=1,
        line={"color": DECADE_COLOR, "width": 1.5},
    )

# Start / end year labels
for x_pos, anchor, label in [(0.01, "left", str(first)), (0.99, "right", str(last))]:
    fig.add_annotation(
        x=x_pos,
        y=-0.04,
        text=label,
        showarrow=False,
        font={"size": 16, "color": INK_MUTED},
        xanchor=anchor,
        yanchor="top",
        xref="paper",
        yref="paper",
    )

# Style
fig.update_layout(
    autosize=False,
    title={
        "text": "heatmap-stripes-climate · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    xaxis={
        "showgrid": False,
        "showticklabels": False,
        "zeroline": False,
        "showline": False,
        "range": [first - 0.5, last + 0.5],
    },
    yaxis={"showgrid": False, "showticklabels": False, "zeroline": False, "showline": False, "fixedrange": True},
    margin={"l": 20, "r": 20, "t": 70, "b": 40},
    showlegend=False,
)

# Save: landscape 3200×1800 canvas
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(
    f"plot-{THEME}.html",
    include_plotlyjs="cdn",
    config={"displayModeBar": False, "scrollZoom": False, "staticPlot": False},
)
