"""anyplot.ai
stem-basic: Basic Stem Plot
Library: plotly 6.9.0 | Python 3.13.14
Quality: pending | Updated: 2026-07-25
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens (Imprint palette)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.10)" if THEME == "light" else "rgba(240,239,232,0.10)"
BRAND = "#009E73"  # Imprint palette position 1

# Column constants
SAMPLE = "Sample Index (n)"  # role: x
AMPLITUDE = "Amplitude (a.u.)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("signal.csv")
np.random.seed(42)
n = np.arange(0, 30)
df = pd.DataFrame({SAMPLE: n, AMPLITUDE: np.exp(-n / 10) * np.cos(n * 0.8) + np.random.randn(30) * 0.05})

# Plot
BASELINE = 0

# One trace for all stems: each stem is a baseline-to-value segment, separated by a gap
stem_x = np.repeat(df[SAMPLE].to_numpy(), 3)
stem_y = np.column_stack([np.full(len(df), BASELINE), df[AMPLITUDE], np.full(len(df), np.nan)]).ravel()

fig = go.Figure()

fig.add_trace(
    go.Scatter(x=stem_x, y=stem_y, mode="lines", line={"color": BRAND, "width": 3}, showlegend=False, hoverinfo="skip")
)

fig.add_trace(
    go.Scatter(
        x=df[SAMPLE],
        y=df[AMPLITUDE],
        mode="markers",
        marker={"color": BRAND, "size": 16, "line": {"color": PAGE_BG, "width": 2}},
        showlegend=False,
        hovertemplate="Sample: %{x}<br>Amplitude: %{y:.3f}<extra></extra>",
    )
)

# Baseline
fig.add_hline(y=BASELINE, line={"color": INK_SOFT, "width": 2})

# Style
fig.update_layout(
    autosize=False,
    width=800,
    height=450,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    title={
        "text": "stem-basic · python · plotly · anyplot.ai",
        "font": {"size": 20, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    xaxis={
        "title": {"text": SAMPLE, "font": {"size": 17, "color": INK}},
        "tickfont": {"size": 13, "color": INK_SOFT},
        "gridcolor": GRID,
        "gridwidth": 1,
        "zeroline": False,
        "linecolor": INK_SOFT,
    },
    yaxis={
        "title": {"text": AMPLITUDE, "font": {"size": 17, "color": INK}},
        "tickfont": {"size": 13, "color": INK_SOFT},
        "gridcolor": GRID,
        "gridwidth": 1,
        "zeroline": False,
        "linecolor": INK_SOFT,
    },
    margin={"l": 70, "r": 35, "t": 60, "b": 60},
    showlegend=False,
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
