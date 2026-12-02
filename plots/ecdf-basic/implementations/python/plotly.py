"""anyplot.ai
ecdf-basic: Basic ECDF Plot
Library: plotly 6.8.0 | Python 3.13.14
Quality: pending | Updated: 2026-06-25
"""

import os
import sys


# Remove the script's own directory from sys.path so this file doesn't shadow
# the installed plotly package (script is named plotly.py).
sys.path = [p for p in sys.path if p not in ("", os.path.dirname(os.path.abspath(__file__)))]

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: first series is always brand green
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
LATENCY = "Response time (ms)"  # role: values

# Data: replace this block with your own table, for example df = pd.read_csv("latency.csv")
# HTTP API response times for 400 requests; lognormal gives the long right tail of real latency
rng = np.random.default_rng(42)
df = pd.DataFrame({LATENCY: rng.lognormal(mean=4.8, sigma=0.5, size=400)})

# Plot
sorted_values = np.sort(df[LATENCY].dropna().to_numpy())
n = len(sorted_values)
# Start at 0 on the smallest observation, then step by 1/n at every data point
x = np.concatenate([sorted_values[:1], sorted_values])
y = np.concatenate([[0.0], np.arange(1, n + 1) / n])

fig = go.Figure()
fig.add_trace(
    go.Scatter(
        x=x,
        y=y,
        mode="lines",
        line={"color": IMPRINT_PALETTE[0], "width": 2.5, "shape": "hv"},
        hovertemplate="<b>Response time</b>: %{x:.1f} ms<br><b>Cumulative</b>: %{y:.1%}<extra></extra>",
        showlegend=False,
    )
)

# Style
title_text = "HTTP API Latency · ecdf-basic · python · plotly · anyplot.ai"
fig.update_layout(
    autosize=False,
    title={"text": title_text, "font": {"size": 16, "color": INK}, "x": 0.5, "xanchor": "center", "y": 0.95},
    xaxis={
        "title": {"text": LATENCY, "font": {"size": 12, "color": INK}, "standoff": 12},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "gridcolor": GRID,
        "gridwidth": 1,
        "linecolor": INK_SOFT,
        "zeroline": False,
        "showline": False,
        "mirror": False,
    },
    yaxis={
        "title": {"text": "Cumulative proportion", "font": {"size": 12, "color": INK}, "standoff": 12},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "gridcolor": GRID,
        "gridwidth": 1,
        "linecolor": INK_SOFT,
        "zeroline": False,
        "showline": False,
        "mirror": False,
        "range": [0, 1.02],
        "tickformat": ".1f",
        "dtick": 0.1,
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK, "family": "Inter, Helvetica Neue, Arial, sans-serif"},
    margin={"l": 80, "r": 40, "t": 80, "b": 60},
    hovermode="x unified",
    hoverlabel={"bgcolor": ELEVATED_BG, "bordercolor": INK_SOFT, "font": {"color": INK, "size": 12}, "align": "left"},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(
    f"plot-{THEME}.html",
    include_plotlyjs="cdn",
    config={
        "displaylogo": False,
        "modeBarButtonsToRemove": ["lasso2d", "select2d", "autoScale2d"],
        "toImageButtonOptions": {"format": "png", "filename": "ecdf-basic-plotly"},
    },
)
