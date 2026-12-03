""" anyplot.ai
bubble-basic: Basic Bubble Chart
Library: plotly 7.1.0 | Python 3.14.10
Quality: 86/100 | Updated: 2026-12-03
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: a single series uses position 1
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
RD_SPEND = "R&D Spend (% of Revenue)"  # role: x
PMF_SCORE = "Product-Market-Fit Score"  # role: y
REVENUE = "Revenue ($M)"  # role: size

# Data: replace this block with your own table, for example df = pd.read_csv("companies.csv")
np.random.seed(42)
n = 62
rd_pct = np.random.uniform(4, 42, n)
pmf = np.clip(rd_pct * 1.3 + np.random.normal(0, 17, n) + 18, 8, 98)
revenue_m = np.clip(np.abs(np.random.normal(750, 380, n)), 40, 2200)
df = pd.DataFrame({RD_SPEND: rd_pct, PMF_SCORE: pmf, REVENUE: revenue_m})

# Plot: reads only df and the constants above
# A row without all three values has no bubble to draw
table = df.dropna(subset=[RD_SPEND, PMF_SCORE, REVENUE])

# Area-based sizing: the largest bubble gets a 34 px diameter, area scales linearly with revenue
sizeref = 2.0 * table[REVENUE].max() / (34.0**2)
size_marker = {
    "sizemode": "area",
    "sizeref": sizeref,
    "sizemin": 5,
    "opacity": 0.5,
    "line": {"width": 2, "color": PAGE_BG},
}

title = "R&D Investment vs. Product-Market Fit · bubble-basic · python · plotly · anyplot.ai"
title_size = max(11, round(16 * 67 / len(title))) if len(title) > 67 else 16

fig = go.Figure()
fig.add_trace(
    go.Scatter(
        x=table[RD_SPEND],
        y=table[PMF_SCORE],
        mode="markers",
        customdata=table[REVENUE],
        marker={**size_marker, "size": table[REVENUE], "color": IMPRINT_PALETTE[0]},
        hovertemplate=(
            f"<b>{RD_SPEND}:</b> %{{x:.1f}}<br><b>{PMF_SCORE}:</b> %{{y:.0f}}<br><b>{REVENUE}:</b> %{{customdata:.0f}}"
            "<extra></extra>"
        ),
    )
)

# Size legend: reference bubbles drawn exactly like the data marks, on a small side axis so
# they keep the plot's pixel scale (plotly's own legend clamps marker sizes)
refs = np.round(np.nanpercentile(table[REVENUE], [10, 50, 95]), -1)
fig.add_trace(
    go.Scatter(
        x=[0] * len(refs),
        y=list(range(len(refs), 0, -1)),
        xaxis="x2",
        yaxis="y2",
        mode="markers+text",
        marker={**size_marker, "size": refs, "color": IMPRINT_PALETTE[0]},
        text=[f"${ref:,.0f}M" for ref in refs],
        textposition="middle right",
        textfont={"size": 10, "color": INK_SOFT},
        hoverinfo="skip",
    )
)

fig.update_layout(
    autosize=False,
    title={"text": title, "font": {"size": title_size, "color": INK}, "x": 0.5, "xanchor": "center"},
    xaxis={
        "domain": [0, 0.79],
        "title": {"text": RD_SPEND, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "gridcolor": GRID,
        "gridwidth": 1,
        "linecolor": INK_SOFT,
        "zeroline": False,
        "ticks": "",
    },
    yaxis={
        "title": {"text": PMF_SCORE, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "gridcolor": GRID,
        "gridwidth": 1,
        "linecolor": INK_SOFT,
        "zeroline": False,
        "ticks": "",
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK, "family": "Lato, 'DejaVu Sans', sans-serif"},
    showlegend=False,
    xaxis2={
        "domain": [0.82, 0.995],
        "range": [-0.55, 3.2],
        "visible": True,
        "showgrid": False,
        "zeroline": False,
        "showticklabels": False,
        "ticks": "",
        "showline": True,
        "mirror": True,
        "linecolor": INK_SOFT,
        "linewidth": 0.5,
        "anchor": "y2",
    },
    yaxis2={
        "domain": [0.55, 0.88],
        "range": [0.4, 3.6],
        "showgrid": False,
        "zeroline": False,
        "showticklabels": False,
        "ticks": "",
        "showline": True,
        "mirror": True,
        "linecolor": INK_SOFT,
        "linewidth": 0.5,
        "anchor": "x2",
    },
    annotations=[
        {
            "text": REVENUE,
            "xref": "paper",
            "yref": "paper",
            "x": 0.9075,
            "y": 0.885,
            "yanchor": "bottom",
            "showarrow": False,
            "font": {"size": 10, "color": INK},
        }
    ],
    margin={"l": 80, "r": 40, "t": 60, "b": 60},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
