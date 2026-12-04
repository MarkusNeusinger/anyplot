"""anyplot.ai
histogram-overlapping: Overlapping Histograms
Library: plotly 6.9.0 | Python 3.13.15
Quality: pending | Updated: 2026-08-18
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
BIN_SIZE = 3  # one shared bin width, so every group's bars cover the same intervals

# Columns: set these to your table's column names
HEIGHT = "Height (cm)"  # role: values
SEX = "Sex"  # role: group

# Data: replace this block with your own table, for example df = pd.read_csv("heights.csv")
np.random.seed(42)
df = pd.DataFrame(
    {
        HEIGHT: np.concatenate([np.random.normal(175, 7, 200), np.random.normal(162, 6, 200)]),
        SEX: ["Male"] * 200 + ["Female"] * 200,
    }
)

# Plot
bins = dict(
    start=np.floor(df[HEIGHT].min() / BIN_SIZE) * BIN_SIZE,
    end=np.ceil(df[HEIGHT].max() / BIN_SIZE) * BIN_SIZE,
    size=BIN_SIZE,
)
means = df.groupby(SEX, sort=False)[HEIGHT].mean()

fig = go.Figure()

# Semi-transparent fills keep every group visible where the distributions overlap
for i, (group, rows) in enumerate(df.groupby(SEX, sort=False)):
    fig.add_trace(
        go.Histogram(
            x=rows[HEIGHT],
            name=str(group),
            marker=dict(color=IMPRINT_PALETTE[i], line=dict(color=INK_SOFT, width=1)),
            opacity=0.55,
            xbins=bins,
        )
    )

# Overlay mode: every group rises from the same zero baseline
fig.update_layout(barmode="overlay")

# Mean reference lines in each group's color call out the central-tendency gap
for i, mean in enumerate(means):
    fig.add_vline(x=mean, line=dict(color=IMPRINT_PALETTE[i], dash="dash", width=2))

callout = "  ·  ".join(f"{group} mean {mean:.0f} cm" for group, mean in means.items())
callout += f"  ·  Δ {means.max() - means.min():.0f} cm"
fig.add_annotation(
    xref="paper",
    yref="paper",
    x=0.02,
    y=0.99,
    xanchor="left",
    yanchor="top",
    align="left",
    showarrow=False,
    text=callout,
    font=dict(size=10, color=INK_SOFT),
    bgcolor=ELEVATED_BG,
    bordercolor=INK_SOFT,
    borderwidth=1,
    borderpad=6,
)

# Layout styling for 3200x1800 px output (width=800, height=450, scale=4)
fig.update_layout(
    autosize=False,
    title=dict(
        text="histogram-overlapping · python · plotly · anyplot.ai",
        font=dict(size=18, color=INK),
        x=0.5,
        xanchor="center",
    ),
    xaxis=dict(
        title=dict(text=HEIGHT, font=dict(size=12, color=INK)),
        tickfont=dict(size=10, color=INK_SOFT),
        showgrid=False,
        linecolor=INK_SOFT,
        zerolinecolor=INK_SOFT,
    ),
    yaxis=dict(
        title=dict(text="Frequency", font=dict(size=12, color=INK)),
        tickfont=dict(size=10, color=INK_SOFT),
        showgrid=True,
        gridcolor=GRID,
        linecolor=INK_SOFT,
        zerolinecolor=INK_SOFT,
    ),
    legend=dict(
        font=dict(size=10, color=INK_SOFT),
        x=0.98,
        y=0.98,
        xanchor="right",
        yanchor="top",
        bgcolor=ELEVATED_BG,
        bordercolor=INK_SOFT,
        borderwidth=1,
    ),
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    margin=dict(l=80, r=40, t=80, b=60),
)

# Save as PNG (3200 x 1800 px)
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)

# Save interactive HTML version
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
