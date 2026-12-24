"""anyplot.ai
histogram-2d: 2D Histogram Heatmap
Library: plotly 7.1.0 | Python 3.14.11
Quality: pending | Updated: 2026-12-24
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.10)" if THEME == "light" else "rgba(240,239,232,0.10)"

# Imprint palette: position 1 for the single-series marginals
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for fields (colored cells that fill the plot)
SEQ_FIELDS = (
    [[0.0, "#66E2B2"], [0.369, "#009E73"], [0.803, "#024582"], [1.0, "#351E45"]]
    if THEME == "light"
    else [[0.0, "#404C02"], [0.487, "#009E73"], [1.0, "#CDD9FF"]]
)

# Constants
N_BINS = 20  # bins per axis

# Columns: set these to your table's column names
AGE = "Customer age (years)"  # role: x
PURCHASES = "Annual purchases (count)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("customers.csv")
# Customer age vs annual purchase frequency in retail market research
rng = np.random.default_rng(42)
n_points = 5000
# Two customer segments: a broad mid-age core and a smaller, younger, high-frequency segment
n_young = int(n_points * 2 * 0.3)
core = rng.multivariate_normal([50, 18], [[110, 25], [25, 45]], n_points * 2 - n_young)
young = rng.multivariate_normal([28, 40], [[30, -12], [-12, 40]], n_young)
draws = rng.permutation(np.vstack([core, young]))
# Keep only draws inside the realistic ranges (no clipping, so no artificial pile-ups at the bounds)
inside = (draws[:, 0] >= 18) & (draws[:, 0] <= 85) & (draws[:, 1] >= 0) & (draws[:, 1] <= 80)
draws = draws[inside][:n_points]
df = pd.DataFrame({AGE: draws[:, 0], PURCHASES: draws[:, 1]})

# Plot
# One shared bin grid, so the marginal bars sit exactly over the heatmap bins they summarize
xbins = dict(start=df[AGE].min(), end=df[AGE].max(), size=(df[AGE].max() - df[AGE].min()) / N_BINS)
ybins = dict(
    start=df[PURCHASES].min(), end=df[PURCHASES].max(), size=(df[PURCHASES].max() - df[PURCHASES].min()) / N_BINS
)

fig = make_subplots(
    rows=2,
    cols=2,
    column_widths=[0.82, 0.18],
    row_heights=[0.18, 0.82],
    horizontal_spacing=0.01,
    vertical_spacing=0.015,
    shared_xaxes=True,
    shared_yaxes=True,
    specs=[[{"type": "histogram"}, None], [{"type": "histogram2d"}, {"type": "histogram"}]],
)

# Main 2D histogram heatmap
# Bin counts on the shared grid; empty bins become NaN so the page shows through
counts, x_edges, y_edges = np.histogram2d(
    df[AGE],
    df[PURCHASES],
    bins=N_BINS,
    range=[[df[AGE].min(), df[AGE].max()], [df[PURCHASES].min(), df[PURCHASES].max()]],
)
counts = np.where(counts > 0, counts, np.nan).T
fig.add_trace(
    go.Heatmap(
        x=(x_edges[:-1] + x_edges[1:]) / 2,
        y=(y_edges[:-1] + y_edges[1:]) / 2,
        z=counts,
        colorscale=SEQ_FIELDS,
        hoverongaps=False,
        xgap=0,
        ygap=0,
        colorbar=dict(
            title=dict(text="Count", font=dict(size=12, color=INK)),
            tickfont=dict(size=10, color=INK_SOFT),
            len=0.8,
            y=0.4,
            yanchor="middle",
            thickness=14,
            outlinewidth=0,
        ),
    ),
    row=2,
    col=1,
)

# Marginal histogram for age (top)
fig.add_trace(
    go.Histogram(x=df[AGE], xbins=xbins, marker=dict(color=IMPRINT_PALETTE[0], line=dict(width=0)), showlegend=False),
    row=1,
    col=1,
)

# Marginal histogram for purchases (right)
fig.add_trace(
    go.Histogram(
        y=df[PURCHASES], ybins=ybins, marker=dict(color=IMPRINT_PALETTE[0], line=dict(width=0)), showlegend=False
    ),
    row=2,
    col=2,
)

fig.update_layout(
    autosize=False,
    margin=dict(l=70, r=20, t=50, b=55),
    title=dict(
        text="histogram-2d · python · plotly · anyplot.ai", font=dict(size=18, color=INK), x=0.5, xanchor="center"
    ),
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font=dict(color=INK),
    bargap=0.02,
)

# Main plot axes: titles come from the column constants
fig.update_xaxes(
    title=dict(text=AGE, font=dict(size=13, color=INK)),
    tickfont=dict(size=11, color=INK_SOFT),
    gridcolor=GRID,
    linecolor=INK_SOFT,
    row=2,
    col=1,
)
fig.update_yaxes(
    title=dict(text=PURCHASES, font=dict(size=13, color=INK)),
    tickfont=dict(size=11, color=INK_SOFT),
    gridcolor=GRID,
    linecolor=INK_SOFT,
    row=2,
    col=1,
)

# Marginal axes: no tick labels, they share the main axes
fig.update_xaxes(showticklabels=False, gridcolor=GRID, linecolor=INK_SOFT, row=1, col=1)
fig.update_yaxes(showticklabels=False, gridcolor=GRID, linecolor=INK_SOFT, row=1, col=1)
fig.update_xaxes(showticklabels=False, gridcolor=GRID, linecolor=INK_SOFT, row=2, col=2)
fig.update_yaxes(showticklabels=False, gridcolor=GRID, linecolor=INK_SOFT, row=2, col=2)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
