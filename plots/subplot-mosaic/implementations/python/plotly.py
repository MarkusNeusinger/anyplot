""" anyplot.ai
subplot-mosaic: Mosaic Subplot Layout with Varying Sizes
Library: plotly 7.1.0 | Python 3.14.10
Quality: 84/100 | Updated: 2026-12-03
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

# Imprint palette: all eight positions, one per panel in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
MOSAIC = "AAB;CCD;EFG"  # one letter per panel; a repeated letter spans those cells
ROW_HEIGHTS = [0.40, 0.33, 0.27]  # the primary row is the tallest
COLUMN_WIDTHS = [0.33, 0.33, 0.34]
AREA, BAR, HBAR = "area", "bar", "hbar"  # plot types a panel can hold


def hex_to_rgba(color, alpha):
    return f"rgba({int(color[1:3], 16)}, {int(color[3:5], 16)}, {int(color[5:7], 16)}, {alpha})"


# Columns: set these to your table's column names
PANEL = "Panel"  # role: extra
KIND = "Plot type"  # role: extra
X = "x"  # role: x
Y = "y"  # role: y
X_TITLE = "x title"  # role: extra
Y_TITLE = "y title"  # role: extra

# Data: replace this block with your own table, one row per mark, panels in mosaic-letter order
rng = np.random.default_rng(42)
revenue = 50000 + np.cumsum(rng.normal(0, 1000, 120)) + np.arange(120) * 200
months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun"]
categories = ["Electronics", "Clothing", "Food", "Books", "Sports"]
orders = rng.normal(50, 15, 100)
parts = [
    (
        "Revenue Trend (Overview)",
        AREA,
        pd.date_range("2024-01-01", periods=120).strftime("%Y-%m-%d"),
        np.maximum(revenue, 30000),
        "Date",
        "Revenue ($)",
    ),
    ("Monthly Sales", BAR, months, [42000, 48000, 51000, 46000, 58000, 62000], "Month", "Sales ($)"),
    (
        "Orders vs. Basket Value",
        "scatter",
        orders,
        orders * 0.7 + rng.normal(0, 10, 100) + 20,
        "Orders per day",
        "Basket value ($)",
    ),
    ("Category Distribution", HBAR, categories, [35, 28, 22, 15, 18], "Units sold (thousands)", ""),
    ("Efficiency", AREA, np.arange(30), rng.random(30) * 20 + 80, "Day", "%"),
    ("Quality Score", AREA, np.arange(30), rng.random(30) * 15 + 60, "Day", "Score"),
    ("Response Time", AREA, np.arange(30), rng.random(30) * 25 + 45, "Day", "ms"),
]
df = pd.concat(
    [
        pd.DataFrame({PANEL: title, KIND: kind, X: list(x), Y: list(y), X_TITLE: xt, Y_TITLE: yt})
        for title, kind, x, y, xt, yt in parts
    ],
    ignore_index=True,
)

# Plot: reads only df and the constants above
panels = list(df.groupby(PANEL, sort=False))
letters = list(dict.fromkeys(MOSAIC.replace(";", "")))
grid = MOSAIC.split(";")
specs = [[None] * len(grid[0]) for _ in grid]
cells = {}
for letter in letters:
    row = next(r for r, line in enumerate(grid) if letter in line)
    first = grid[row].index(letter)
    span = grid[row].count(letter)
    specs[row][first] = {"colspan": span}
    cells[letter] = (row + 1, first + 1)

fig = make_subplots(
    rows=len(grid),
    cols=len(grid[0]),
    specs=specs,
    row_heights=ROW_HEIGHTS,
    column_widths=COLUMN_WIDTHS,
    subplot_titles=[title for title, _ in panels],
    vertical_spacing=0.18,
    horizontal_spacing=0.10,
)

for i, ((_title, rows), letter) in enumerate(zip(panels, letters, strict=False)):
    row, col = cells[letter]
    kind = rows[KIND].iloc[0]
    color = IMPRINT_PALETTE[i]
    x, y = rows[X].tolist(), rows[Y].tolist()
    if kind == AREA:
        trace = go.Scatter(
            x=x,
            y=y,
            mode="lines",
            line={"color": color, "width": 2},
            fill="tozeroy",
            fillcolor=hex_to_rgba(color, 0.25),
        )
    elif kind == BAR:
        trace = go.Bar(x=x, y=y, marker_color=color)
    elif kind == HBAR:
        trace = go.Bar(x=y, y=x, orientation="h", marker_color=IMPRINT_PALETTE[: len(x)])
    else:
        trace = go.Scatter(x=x, y=y, mode="markers", marker={"size": 6, "color": color, "opacity": 0.8})
    fig.add_trace(trace, row=row, col=col)
    fig.update_xaxes(title_text=rows[X_TITLE].iloc[0], row=row, col=col)
    if rows[Y_TITLE].iloc[0]:
        fig.update_yaxes(title_text=rows[Y_TITLE].iloc[0], row=row, col=col)
    if kind == AREA and i == 0:
        fig.update_xaxes(tickformat="%b", row=row, col=col)
    if kind == HBAR:
        fig.update_yaxes(autorange="reversed", row=row, col=col)
    if kind in (AREA, BAR):
        fig.update_yaxes(rangemode="tozero", row=row, col=col)

# Style
fig.update_layout(
    autosize=False,
    title_x=0.5,
    title={"text": "subplot-mosaic · python · plotly · anyplot.ai", "font": {"size": 16, "color": INK}},
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    showlegend=False,
    margin={"l": 60, "r": 20, "t": 50, "b": 40},
)
axis_style = {
    "tickfont": {"size": 10, "color": INK_SOFT},
    "title_font": {"size": 12, "color": INK},
    "title_standoff": 4,
    "gridcolor": GRID,
    "linecolor": INK_SOFT,
    "zerolinecolor": INK_SOFT,
}
fig.update_xaxes(**axis_style)
fig.update_yaxes(**axis_style)
fig.update_annotations(font_size=12, font_color=INK)

fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
