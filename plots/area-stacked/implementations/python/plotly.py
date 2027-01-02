"""anyplot.ai
area-stacked: Stacked Area Chart
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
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
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette (first series is always brand green)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Column constants
MONTH = "Month"  # role: x
PRODUCTS = ["Software", "Services", "Enterprise", "Consulting"]  # role: y
CATEGORY = "Product Category"  # role: category

# Data - Monthly revenue by product category over 2 years
rng = np.random.default_rng(42)
months = pd.date_range(start="2023-01-01", periods=24, freq="MS")
trend = np.linspace(0, 1, 24)
df = pd.DataFrame(
    {
        MONTH: months,
        "Software": 80000 + 20000 * trend + rng.normal(0, 3000, 24),
        "Services": 60000 + 15000 * trend + rng.normal(0, 2500, 24),
        "Enterprise": 35000 + 15000 * trend + rng.normal(0, 2000, 24),
        "Consulting": 25000 - 8000 * trend + rng.normal(0, 1500, 24),
    }
)
df[PRODUCTS] = df[PRODUCTS].clip(lower=3000).round()

# Plot
fig = go.Figure()
for i, name in enumerate(PRODUCTS):
    fig.add_trace(
        go.Scatter(
            x=df[MONTH],
            y=df[name],
            name=str(name),
            mode="lines",
            line=dict(width=1, color=IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]),
            fill="tozeroy" if i == 0 else "tonexty",
            fillcolor=IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)],
            stackgroup="one",
            hovertemplate=f"<b>{name}</b><br>%{{x|%b %Y}}<br>Revenue: $%{{y:,.0f}}<extra></extra>",
        )
    )

fig.update_layout(
    autosize=False,
    title=dict(
        text="area-stacked · python · plotly · anyplot.ai", font=dict(size=16, color=INK), x=0.5, xanchor="center"
    ),
    xaxis=dict(
        title=dict(text=MONTH, font=dict(size=12, color=INK)),
        tickfont=dict(size=10, color=INK_SOFT),
        tickformat="%b %Y",
        tick0=df[MONTH].min(),
        dtick="M3",
        ticklabelstandoff=8,
        gridcolor=GRID,
        showgrid=True,
        showline=False,
        zeroline=False,
    ),
    yaxis=dict(
        title=dict(text="Monthly Revenue (USD)", font=dict(size=12, color=INK)),
        tickfont=dict(size=10, color=INK_SOFT),
        ticklabelstandoff=8,
        gridcolor=GRID,
        showgrid=True,
        range=[0, df[PRODUCTS].sum(axis=1).max() * 1.08],
        showline=False,
        zeroline=False,
    ),
    legend=dict(
        title=dict(text=CATEGORY, font=dict(size=10, color=INK_SOFT)),
        font=dict(size=10, color=INK_SOFT),
        bgcolor=ELEVATED_BG,
        bordercolor=INK_SOFT,
        borderwidth=1,
        orientation="v",
        yanchor="top",
        y=0.98,
        xanchor="left",
        x=1.01,
        traceorder="reversed",
    ),
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font=dict(color=INK),
    margin=dict(l=80, r=110, t=60, b=60),
    hovermode="x unified",
)

# Save as PNG and HTML
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
