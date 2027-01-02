""" anyplot.ai
sudoku-basic: Basic Sudoku Grid
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import os
import sys


# Remove script's own directory from sys.path so 'plotly.py' doesn't shadow the plotly package
sys.path.pop(0)

import plotly.graph_objects as go


# Theme tokens (Imprint palette chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Data: a partially filled Sudoku puzzle (0 = empty cell); replace with your own 9x9 grid
grid = [
    [5, 3, 0, 0, 7, 0, 0, 0, 0],
    [6, 0, 0, 1, 9, 5, 0, 0, 0],
    [0, 9, 8, 0, 0, 0, 0, 6, 0],
    [8, 0, 0, 0, 6, 0, 0, 0, 3],
    [4, 0, 0, 8, 0, 3, 0, 0, 1],
    [7, 0, 0, 0, 2, 0, 0, 0, 6],
    [0, 6, 0, 0, 0, 0, 2, 8, 0],
    [0, 0, 0, 4, 1, 9, 0, 0, 5],
    [0, 0, 0, 0, 8, 0, 0, 7, 9],
]

# Plot
N = len(grid)
BOX = round(N**0.5)
BOX_TINT = "rgba(26,26,23,0.05)" if THEME == "light" else "rgba(240,239,232,0.06)"

fig = go.Figure()

# Faint checkerboard tint on alternate boxes; box boundaries as rects for clean corner joins
shapes = []
for box_row in range(BOX):
    for box_col in range(BOX):
        tinted = (box_row + box_col) % 2 == 1
        shapes.append(
            {
                "type": "rect",
                "x0": box_col * BOX,
                "x1": (box_col + 1) * BOX,
                "y0": box_row * BOX,
                "y1": (box_row + 1) * BOX,
                "fillcolor": BOX_TINT if tinted else "rgba(0,0,0,0)",
                "line": {"color": INK, "width": 5},
                "layer": "below" if tinted else "above",
            }
        )

# Thin lines for individual cell boundaries (skip multiples of BOX: those are box lines)
thin_lines_x = []
thin_lines_y = []
for i in range(N + 1):
    if i % BOX != 0:
        thin_lines_x.extend([i, i, None, 0, N, None])
        thin_lines_y.extend([0, N, None, i, i, None])

fig.add_trace(
    go.Scatter(
        x=thin_lines_x,
        y=thin_lines_y,
        mode="lines",
        line={"color": INK, "width": 1.5},
        hoverinfo="skip",
        showlegend=False,
    )
)

# Given digits as a text trace at the cell centres, row 0 at the top
givens = [
    (col + 0.5, N - 1 - row + 0.5, str(value))
    for row, line in enumerate(grid)
    for col, value in enumerate(line)
    if value != 0
]
fig.add_trace(
    go.Scatter(
        x=[g[0] for g in givens],
        y=[g[1] for g in givens],
        mode="text",
        text=[g[2] for g in givens],
        textfont={"size": 36, "color": INK, "family": "Arial Black"},
        textposition="middle center",
        hoverinfo="skip",
        showlegend=False,
    )
)

# Invisible hover layer with box number and cell context for the HTML output
hover_x = [c + 0.5 for r in range(N) for c in range(N)]
hover_y = [N - 1 - r + 0.5 for r in range(N) for c in range(N)]
hover_text = [
    f"Box {(r // BOX) * BOX + (c // BOX) + 1}, R{r + 1}C{c + 1}"
    + (f" = {grid[r][c]}" if grid[r][c] != 0 else " (empty)")
    for r in range(N)
    for c in range(N)
]
fig.add_trace(
    go.Scatter(
        x=hover_x,
        y=hover_y,
        mode="markers",
        marker={"size": 50, "color": "rgba(0,0,0,0)"},
        hovertext=hover_text,
        hoverinfo="text",
        showlegend=False,
    )
)

# Layout: square canvas (2400x2400) matches the symmetric grid
pad = 0.02 * N
fig.update_layout(
    autosize=False,
    width=600,
    height=600,
    title={
        "text": "sudoku-basic · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    xaxis={
        "showgrid": False,
        "zeroline": False,
        "showticklabels": False,
        "range": [-pad, N + pad],
        "scaleanchor": "y",
        "scaleratio": 1,
        "fixedrange": True,
    },
    yaxis={"showgrid": False, "zeroline": False, "showticklabels": False, "range": [-pad, N + pad], "fixedrange": True},
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK_SOFT},
    shapes=shapes,
    margin={"l": 60, "r": 60, "t": 80, "b": 60},
)

# Save: square 2400x2400 (width=600, height=600, scale=4)
fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
