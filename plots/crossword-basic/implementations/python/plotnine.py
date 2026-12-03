"""anyplot.ai
crossword-basic: Crossword Puzzle Grid
Library: plotnine 0.15.4 | Python 3.13.13
Quality: pending | Updated: 2026-05-20
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    coord_fixed,
    element_blank,
    element_rect,
    element_text,
    geom_text,
    geom_tile,
    ggplot,
    labs,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Constants
BLOCKED = "blocked"  # cell type of a blocking cell
ENTRY = "entry"  # cell type of a letter cell

# Columns
COL = "col"  # role: extra
ROW = "row"  # role: extra
CELL_TYPE = "cell_type"  # role: extra

# Data: 15x15 grid with 180-degree rotational symmetry; replace with your own cell table
size = 15
grid = np.zeros((size, size), dtype=int)
black_positions = [
    (0, 4),
    (0, 10),
    (1, 4),
    (1, 10),
    (2, 4),
    (2, 7),
    (3, 0),
    (3, 7),
    (3, 11),
    (3, 12),
    (3, 13),
    (3, 14),
    (4, 0),
    (4, 1),
    (4, 5),
    (4, 6),
    (4, 9),
    (5, 5),
    (5, 11),
    (6, 2),
    (6, 3),
    (6, 8),
    (6, 13),
    (6, 14),
    (7, 7),
]
for r, c in black_positions:
    grid[r, c] = 1
    grid[size - 1 - r, size - 1 - c] = 1

df = pd.DataFrame(
    [
        {COL: c + 1, ROW: size - r, CELL_TYPE: BLOCKED if grid[r, c] == 1 else ENTRY}
        for r in range(size)
        for c in range(size)
    ]
)

# Plot
n_rows = df[ROW].max()
n_cols = df[COL].max()
blocked = {
    (n_rows - row, col - 1) for col, row, kind in zip(df[COL], df[ROW], df[CELL_TYPE], strict=True) if kind == BLOCKED
}

# Word starts (an across or a down word of two or more cells) numbered in reading order
number_data = []
num = 1
for r in range(n_rows):
    for c in range(n_cols):
        if (r, c) in blocked:
            continue
        starts_across = (c == 0 or (r, c - 1) in blocked) and c < n_cols - 1 and (r, c + 1) not in blocked
        starts_down = (r == 0 or (r - 1, c) in blocked) and r < n_rows - 1 and (r + 1, c) not in blocked
        if starts_across or starts_down:
            number_data.append({COL: c + 1, ROW: n_rows - r, "label": str(num)})
            num += 1
numbers_df = pd.DataFrame(number_data)

# Cell fills: crossword convention — entry cells use a warm tint in light mode for visual depth
ENTRY_FILL = "#F5F3EC" if THEME == "light" else "#FFFFFF"
BLOCKED_FILL = "#1A1A1A"

plot = (
    ggplot(df, aes(x=COL, y=ROW, fill=CELL_TYPE))
    + geom_tile(color=INK_SOFT, size=0.4)
    + scale_fill_manual(values={ENTRY: ENTRY_FILL, BLOCKED: BLOCKED_FILL})
    + geom_text(
        data=numbers_df,
        mapping=aes(x=COL, y=ROW, label="label"),
        size=6,
        ha="left",
        va="top",
        nudge_x=-0.35,
        nudge_y=0.35,
        color="#333333",
        inherit_aes=False,
    )
    + scale_x_continuous(breaks=[], expand=(0, 0))
    + scale_y_continuous(breaks=[], expand=(0, 0))
    + coord_fixed(ratio=1)
    + labs(
        title="crossword-basic · python · plotnine · anyplot.ai",
        subtitle=f"180° rotational symmetry · {len(numbers_df)} numbered positions",
    )
    + theme(
        figure_size=(6, 6),
        plot_title=element_text(size=13, ha="center", color=INK, weight="bold"),
        plot_subtitle=element_text(size=8, ha="center", color=INK_SOFT),
        axis_text=element_blank(),
        axis_title=element_blank(),
        axis_ticks=element_blank(),
        panel_background=element_rect(fill=PAGE_BG),
        panel_border=element_rect(color=INK_SOFT, fill=None, size=0.8),
        panel_grid_major=element_blank(),
        panel_grid_minor=element_blank(),
        legend_position="none",
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_margin=0.02,
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in")
