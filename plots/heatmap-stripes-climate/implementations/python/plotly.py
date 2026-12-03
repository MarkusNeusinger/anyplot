"""anyplot.ai
heatmap-stripes-climate: Climate Warming Stripes
Library: plotly 6.7.0 | Python 3.13.13
Quality: pending | Updated: 2026-06-02
"""

import sys


sys.path = sys.path[1:]  # Prevent self-import: script dir is removed so 'import plotly' finds the package

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"

# Imprint diverging ramp (fields): cold blue → page-colored midpoint → warm red
DIV_FIELDS = [[0.0, "#4467A3"], [0.5, PAGE_BG], [1.0, "#AE3030"]]

# Columns: set these to your table's column names
YEAR = "Year"  # role: year
ANOMALY = "Temperature anomaly (°C)"  # role: anomaly

# Data: replace this block with your own table, for example df = pd.read_csv("anomalies.csv")
np.random.seed(42)
years = np.arange(1850, 2025)
trend = np.linspace(-0.35, 0.85, len(years))
noise = np.random.normal(0, 0.12, len(years))
volcanic_events = {1883: -0.25, 1912: -0.15, 1942: -0.20, 1991: -0.15}
volcanic_dips = np.zeros(len(years))
for year, dip in volcanic_events.items():
    volcanic_dips[year - years[0]] = dip
df = pd.DataFrame({YEAR: years, ANOMALY: trend + noise + volcanic_dips})

# Plot: reads only df and the constants above
anomalies = df[ANOMALY].to_numpy()
vmax = np.nanmax(np.abs(anomalies))

# Hover category per stripe
labels = np.where(
    anomalies > 0.3,
    "Strong warming",
    np.where(anomalies > 0, "Warm", np.where(anomalies > -0.3, "Cool", "Strong cooling")),
)

fig = go.Figure(
    data=go.Heatmap(
        z=[anomalies],
        x=df[YEAR],
        y=[""],
        colorscale=DIV_FIELDS,
        zmin=-vmax,
        zmax=vmax,
        showscale=False,
        xgap=0,
        ygap=0,
        customdata=[labels],
        hovertemplate="<b>%{x}</b><br>Anomaly: %{z:+.2f} °C<br>%{customdata}<extra></extra>",
    )
)

title_text = "heatmap-stripes-climate · python · plotly · anyplot.ai"
fig.update_layout(
    autosize=False,
    title={"text": title_text, "font": {"size": 16, "color": INK}, "x": 0.5, "xanchor": "center"},
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    xaxis={
        "showgrid": False,
        "showticklabels": False,
        "zeroline": False,
        "showline": False,
        "ticks": "",
        "range": [df[YEAR].min() - 0.5, df[YEAR].max() + 0.5],
    },
    yaxis={
        "showgrid": False,
        "showticklabels": False,
        "zeroline": False,
        "showline": False,
        "ticks": "",
        "fixedrange": True,
    },
    margin={"l": 20, "r": 20, "t": 70, "b": 20},
    showlegend=False,
)

# Save — landscape 3200×1800 canvas
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(
    f"plot-{THEME}.html",
    include_plotlyjs="cdn",
    config={"displayModeBar": False, "scrollZoom": False, "staticPlot": False},
)
