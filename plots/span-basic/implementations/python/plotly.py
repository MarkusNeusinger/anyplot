""" anyplot.ai
span-basic: Basic Span Plot (Highlighted Region)
Library: plotly 7.1.0 | Python 3.14.10
Quality: 86/100 | Updated: 2026-12-02
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette — first series always brand green; recession reaches the
# deferred semantic-red anchor (bad/loss economic event), target zone takes
# the next canonical slot (lavender)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]
RECESSION_COLOR = IMPRINT_PALETTE[4]
TARGET_COLOR = IMPRINT_PALETTE[1]

# Constants
HORIZONTAL = "horizontal"  # span along the y-axis; any other direction spans the x-axis

# Columns: set these to your table's column names
START = "Start"  # role: start
END = "End"  # role: end
DIRECTION = "Direction"  # role: direction
LABEL = "Label"  # role: extra
YEAR = "Year"  # role: extra
INDEX = "Economic Index (base = 100)"  # role: extra

# Data: economic indicator over a decade, with a recession dip and a growth target band.
# Rows with a Year are points of the series; rows with a Start are spans drawn over it.
np.random.seed(42)
base_values = np.array([100, 105, 110, 95, 85, 90, 100, 108, 115, 120])
points = pd.DataFrame({YEAR: np.arange(2005, 2015), INDEX: base_values + np.random.randn(len(base_values)) * 3})
spans = pd.DataFrame(
    {
        START: [105, 2007.5],
        END: [115, 2009.5],
        DIRECTION: ["horizontal", "vertical"],
        LABEL: ["Target Zone (105-115)", "Recession (2008-2009)"],
    }
)
df = pd.concat([points, spans], ignore_index=True)

# Plot
fig = go.Figure()

for start, end, direction, label in df.dropna(subset=[START])[[START, END, DIRECTION, LABEL]].itertuples(index=False):
    horizontal = direction == HORIZONTAL
    add_span = fig.add_hrect if horizontal else fig.add_vrect
    bounds = dict(y0=start, y1=end) if horizontal else dict(x0=start, x1=end)
    add_span(
        **bounds,
        fillcolor=TARGET_COLOR if horizontal else RECESSION_COLOR,
        opacity=0.25,
        line_width=0,
        layer="below",
        annotation_text=label,
        annotation_position="top left",
        annotation=dict(font=dict(size=12, color=INK)),
    )

fig.add_trace(
    go.Scatter(
        x=df[YEAR].dropna(),
        y=df[INDEX].dropna(),
        mode="lines+markers",
        line=dict(color=BRAND, width=3.5),
        marker=dict(size=13, color=BRAND, line=dict(color=PAGE_BG, width=1.5)),
        name="Economic Index",
    )
)

# Layout — theme-adaptive chrome, 3200x1800 canvas (see prompts/library/plotly.md)
title = "span-basic · python · plotly · anyplot.ai"
fig.update_layout(
    autosize=False,
    width=800,
    height=450,
    margin=dict(l=80, r=40, t=80, b=60),
    title=dict(text=title, font=dict(size=16, color=INK), x=0.5, xanchor="center"),
    xaxis=dict(
        title=dict(text=YEAR, font=dict(size=12, color=INK)),
        tickfont=dict(size=10, color=INK_SOFT),
        dtick=1,
        showline=True,
        linecolor=INK_SOFT,
        zerolinecolor=INK_SOFT,
        gridcolor=GRID,
    ),
    yaxis=dict(
        title=dict(text=INDEX, font=dict(size=12, color=INK)),
        tickfont=dict(size=10, color=INK_SOFT),
        showline=True,
        linecolor=INK_SOFT,
        zerolinecolor=INK_SOFT,
        gridcolor=GRID,
    ),
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font=dict(color=INK),
    showlegend=True,
    legend=dict(
        font=dict(size=10, color=INK_SOFT),
        bgcolor=ELEVATED_BG,
        bordercolor=INK_SOFT,
        borderwidth=1,
        x=0.02,
        y=0.02,
        xanchor="left",
        yanchor="bottom",
    ),
)

# Save (PNG + HTML, 3200x1800 px)
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
