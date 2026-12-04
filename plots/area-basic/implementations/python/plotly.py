"""anyplot.ai
area-basic: Basic Area Chart
Library: plotly 6.7.0 | Python 3.13.13
Quality: pending | Updated: 2026-05-28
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
BRAND = "#009E73"

# Fill colors (stronger gradient for visible area effect)
FILL_TOP = "rgba(0,158,115,0.45)" if THEME == "light" else "rgba(0,158,115,0.35)"
FILL_BOT = "rgba(0,158,115,0.06)"

# Columns
DATE = "Date (Q1 2024)"  # role: x
VISITORS = "Visitors (daily count)"  # role: y

# Data - daily website visitors over a quarter
np.random.seed(42)
dates = pd.date_range("2024-01-01", periods=90, freq="D")
weekly_pattern = 1200 * np.sin(np.arange(90) * 2 * np.pi / 7)
noise = np.random.randn(90) * 400
visitors = np.maximum(5000 + np.linspace(0, 2500, 90) + weekly_pattern + noise, 1500).astype(int)
df = pd.DataFrame({DATE: dates, VISITORS: visitors})

# Plot
# Title font size (scale to 67-char baseline)
title = "Daily Website Visitors · area-basic · python · plotly · anyplot.ai"
title_fontsize = round(16 * (67 / len(title))) if len(title) > 67 else 16

fig = go.Figure()

fig.add_trace(
    go.Scatter(
        x=df[DATE],
        y=df[VISITORS],
        mode="lines",
        fill="tozeroy",
        fillcolor=FILL_TOP,
        fillgradient={"type": "vertical", "colorscale": [[0.0, FILL_BOT], [1.0, FILL_TOP]]},
        line={"color": BRAND, "width": 2.5},
        name="Daily Visitors",
        hovertemplate="<b>%{x|%b %d, %Y}</b><br>Visitors: %{y:,}<extra></extra>",
    )
)

# Layout
fig.update_layout(
    autosize=False,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    title={"text": title, "font": {"size": title_fontsize, "color": INK}, "x": 0.5, "xanchor": "center"},
    xaxis={
        "title": {"text": DATE, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "showgrid": True,
        "gridcolor": GRID,
        "linecolor": INK_SOFT,
        "zerolinecolor": INK_SOFT,
        "dtick": "M1",
        "tickformat": "%b %Y",
        "spikemode": "across",
        "spikethickness": 1,
        "spikecolor": "rgba(0,158,115,0.4)",
        "spikedash": "dot",
        "rangeslider": {"visible": False},
        "rangeselector": {
            "buttons": [
                {"count": 7, "label": "1W", "step": "day", "stepmode": "backward"},
                {"count": 1, "label": "1M", "step": "month", "stepmode": "backward"},
                {"step": "all", "label": "All"},
            ],
            "font": {"size": 10},
            "bgcolor": ELEVATED_BG,
            "bordercolor": INK_SOFT,
        },
    },
    yaxis={
        "title": {"text": VISITORS, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "showgrid": True,
        "gridcolor": GRID,
        "linecolor": INK_SOFT,
        "zerolinecolor": INK_SOFT,
        "tickformat": ",",
        "rangemode": "tozero",
        "spikemode": "across",
        "spikethickness": 1,
        "spikecolor": "rgba(0,158,115,0.4)",
        "spikedash": "dot",
    },
    showlegend=True,
    legend={
        "x": 0.02,
        "y": 0.98,
        "font": {"size": 10, "color": INK_SOFT},
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
    },
    margin={"l": 80, "r": 40, "t": 80, "b": 60},
    hovermode="x unified",
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)

fig.update_layout(xaxis_rangeslider_visible=True)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
