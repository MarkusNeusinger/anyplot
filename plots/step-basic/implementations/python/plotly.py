"""anyplot.ai
step-basic: Basic Step Plot
Library: plotly 6.9.0 | Python 3.13.14
Quality: pending | Created: 2026-07-25
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens (Imprint palette — theme-adaptive chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns
MONTH = "Month"  # role: x
SALES = "Cumulative Sales ($)"  # role: y

# Data - Monthly cumulative sales showing discrete jumps
np.random.seed(42)
months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
monthly_sales = np.random.randint(15000, 45000, size=len(months))
df = pd.DataFrame({MONTH: months, SALES: np.cumsum(monthly_sales)})

# Plot
fig = go.Figure()
fig.add_trace(
    go.Scatter(
        x=df[MONTH],
        y=df[SALES],
        mode="lines+markers",
        line={"shape": "hv", "color": IMPRINT_PALETTE[0], "width": 3},
        marker={"size": 11, "color": IMPRINT_PALETTE[0], "line": {"color": PAGE_BG, "width": 2}},
        hovertemplate="<b>%{x}</b><br>Cumulative: $%{y:,.0f}<extra></extra>",
    )
)

# Style
fig.update_layout(
    autosize=False,
    width=800,
    height=450,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    title={
        "text": "step-basic · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    xaxis={
        "title": {"text": MONTH, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "showgrid": False,
        "linecolor": INK_SOFT,
        "zeroline": False,
    },
    yaxis={
        "title": {"text": SALES, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "showgrid": True,
        "gridcolor": GRID,
        "gridwidth": 1,
        "linecolor": INK_SOFT,
        "zeroline": False,
        "rangemode": "tozero",
    },
    showlegend=False,
    margin={"l": 90, "r": 50, "t": 60, "b": 70},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
