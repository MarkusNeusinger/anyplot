"""anyplot.ai
line-multi: Multi-Line Comparison Plot
Library: plotly 6.9.0 | Python 3.13.14
Quality: pending | Updated: 2026-08-05
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens (see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette, canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
SYMBOLS = ["circle", "square", "diamond", "triangle-up", "cross", "x"]  # marker per series, by position
DASHES = ["solid", "solid", "dash", "dot", "dashdot", "longdash"]  # line style per series, by position
Y_TICK_STEP = 50  # y ticks sit on multiples of this step

# Columns: set these to your table's column names
MONTH = "Month"  # role: x
SERIES = ["Electronics", "Clothing", "Home & Garden", "Sports"]  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("sales.csv")
np.random.seed(42)
months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
df = pd.DataFrame(
    {
        MONTH: months,
        SERIES[0]: 150 + np.cumsum(np.random.randn(12) * 10) + np.linspace(0, 50, 12),
        SERIES[1]: 200 + np.cumsum(np.random.randn(12) * 8) + 20 * np.sin(np.linspace(0, 2 * np.pi, 12)),
        SERIES[2]: 100 + np.cumsum(np.random.randn(12) * 6) + np.linspace(0, 30, 12),
        SERIES[3]: 120 + np.cumsum(np.random.randn(12) * 12),
    }
)

# Plot
fig = go.Figure()

for i, name in enumerate(SERIES):
    color = IMPRINT_PALETTE[i]
    fig.add_trace(
        go.Scatter(
            x=df[MONTH],
            y=df[name],
            name=name,
            mode="lines+markers",
            line=dict(color=color, width=3.5, dash=DASHES[i]),
            marker=dict(size=12, symbol=SYMBOLS[i], line=dict(width=1.5, color=PAGE_BG)),
            hovertemplate=f"{name}: %{{y:.0f}} units<extra></extra>",
        )
    )
    # Direct end-of-line value label, in the series color
    fig.add_annotation(
        x=1.02,
        xref="paper",
        y=df[name].iloc[-1],
        yref="y",
        text=f"{df[name].iloc[-1]:.0f}",
        showarrow=False,
        xanchor="left",
        yanchor="middle",
        font=dict(size=14, color=color),
    )

# Callout on the series with the largest relative growth, anchored at the end point the percentage uses
growth = (df[SERIES].iloc[-1] - df[SERIES].iloc[0]) / df[SERIES].iloc[0] * 100
top = growth.idxmax()
fig.add_annotation(
    x=df[MONTH].iloc[-1],
    y=df[top].iloc[-1],
    xref="x",
    yref="y",
    text=f"{top} up {growth[top]:.0f}% since {df[MONTH].iloc[0]}",
    showarrow=True,
    arrowhead=2,
    arrowwidth=1.5,
    arrowcolor=INK_SOFT,
    ax=-110,
    ay=-50,
    font=dict(size=13, color=INK),
    bgcolor=ELEVATED_BG,
    bordercolor=INK_SOFT,
    borderwidth=1,
    borderpad=6,
)

# Y range from the data: lowest tick at or below the minimum, headroom above for the legend
y_low = np.floor(df[SERIES].min().min() / Y_TICK_STEP) * Y_TICK_STEP
y_high = df[SERIES].max().max() + (df[SERIES].max().max() - y_low) * 0.3

# Style
fig.update_layout(
    autosize=False,
    title=dict(
        text="line-multi · python · plotly · anyplot.ai", font=dict(size=16, color=INK), x=0.5, xanchor="center"
    ),
    xaxis=dict(
        title=dict(text=MONTH, font=dict(size=12, color=INK)),
        tickfont=dict(size=10, color=INK_SOFT),
        showgrid=False,
        linecolor=INK_SOFT,
    ),
    yaxis=dict(
        title=dict(text="Sales (Units)", font=dict(size=12, color=INK)),
        tickfont=dict(size=10, color=INK_SOFT),
        showgrid=True,
        gridwidth=1,
        gridcolor=GRID,
        linecolor=INK_SOFT,
        range=[y_low, y_high],
        tick0=y_low,
        dtick=Y_TICK_STEP,
    ),
    legend=dict(
        font=dict(size=10, color=INK_SOFT),
        x=0.02,
        y=0.98,
        xanchor="left",
        yanchor="top",
        bgcolor=ELEVATED_BG,
        bordercolor=INK_SOFT,
        borderwidth=1,
    ),
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    margin=dict(l=80, r=110, t=90, b=70),
    hovermode="x unified",
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
