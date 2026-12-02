"""anyplot.ai
sudoku-basic: Basic Sudoku Grid
Library: plotnine 0.15.7 | Python 3.13.14
Quality: pending | Updated: 2026-06-25
"""

import sys


sys.path.pop(0)  # prevent this file from shadowing the plotnine package

import os

import pandas as pd
from plotnine import (
    aes,
    coord_fixed,
    element_rect,
    element_text,
    geom_segment,
    geom_text,
    geom_tile,
    ggplot,
    labs,
    scale_fill_identity,
    theme,
    theme_void,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Columns of the layer tables built below
X = "x"
Y = "y"
XEND = "xend"
YEND = "yend"
LABEL = "label"
SHADE = "shade"

# Data - a classic partially filled Sudoku puzzle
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

# Plot: derives every layer from grid
size = len(grid)
box = round(size**0.5)
edges = range(size + 1)

df_cells = pd.DataFrame(
    [
        {X: col + 0.5, Y: size - 0.5 - row, LABEL: str(value) if value else ""}
        for row, line in enumerate(grid)
        for col, value in enumerate(line)
    ]
)

# Alternating box backgrounds: a subtle checkerboard (PAGE_BG / ELEVATED_BG)
df_boxes = pd.DataFrame(
    [
        {X: bc * box + box / 2, Y: (box - 1 - br) * box + box / 2, SHADE: ELEVATED_BG if (br + bc) % 2 else PAGE_BG}
        for br in range(box)
        for bc in range(box)
    ]
)

# Cell divisions, 3x3 box separators and the outer border: three line weights
df_thin = pd.DataFrame(
    [seg for i in edges if i % box for seg in ({X: i, XEND: i, Y: 0, YEND: size}, {X: 0, XEND: size, Y: i, YEND: i})]
)
df_box = pd.DataFrame(
    [
        seg
        for i in edges
        if i % box == 0 and 0 < i < size
        for seg in ({X: i, XEND: i, Y: 0, YEND: size}, {X: 0, XEND: size, Y: i, YEND: i})
    ]
)
df_outer = pd.DataFrame(
    [
        {X: 0, XEND: size, Y: 0, YEND: 0},
        {X: 0, XEND: size, Y: size, YEND: size},
        {X: 0, XEND: 0, Y: 0, YEND: size},
        {X: size, XEND: size, Y: 0, YEND: size},
    ]
)

# Plot
title = "sudoku-basic · python · plotnine · anyplot.ai"
plot = (
    ggplot()
    + geom_tile(
        data=df_boxes, mapping=aes(x=X, y=Y, fill=SHADE), color="none", width=box, height=box, show_legend=False
    )
    + scale_fill_identity()
    + geom_segment(data=df_thin, mapping=aes(x=X, y=Y, xend=XEND, yend=YEND), color=INK_MUTED, size=0.4, alpha=0.35)
    + geom_segment(data=df_box, mapping=aes(x=X, y=Y, xend=XEND, yend=YEND), color=INK, size=1.5)
    + geom_segment(data=df_outer, mapping=aes(x=X, y=Y, xend=XEND, yend=YEND), color=INK, size=2.5)
    + geom_text(data=df_cells, mapping=aes(x=X, y=Y, label=LABEL), size=13, color=INK, fontweight="bold")
    + labs(title=title)
    + coord_fixed(ratio=1, xlim=(-0.05, size + 0.05), ylim=(-0.05, size + 0.05))
    + theme_void()
    + theme(
        figure_size=(6, 6),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(size=12, ha="center", weight="bold", color=INK, margin={"b": 10}),
        plot_margin=0.04,
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in", verbose=False)
