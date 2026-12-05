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

# Crossword cells are the same in both themes: white entry cells, solid black blocking cells
ENTRY_FILL = "#FFFFFF"
BLOCKED_FILL = "#1A1A1A"
NUMBER_COLOR = "#333333"

# Column names
COL = "col"  # cell position and type
ROW = "row"  # cell position and type
CELL_TYPE = "cell_type"  # cell position and type
LABEL = "label"  # clue number

# Data: 15x15 grid, black cells in one half, mirrored for 180-degree rotational symmetry
size = 15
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
grid = np.zeros((size, size), dtype=int)
for r, c in black_positions:
    grid[r, c] = 1
    grid[size - 1 - r, size - 1 - c] = 1

df = pd.DataFrame(
    [
        {COL: c + 1, ROW: size - r, CELL_TYPE: "blocked" if grid[r, c] == 1 else "entry"}
        for r in range(size)
        for c in range(size)
    ]
)

# Word starts: entry cells that begin an across or a down word, numbered in reading order
numbers = []
for r in range(size):
    for c in range(size):
        if grid[r, c] == 1:
            continue
        starts_across = (c == 0 or grid[r, c - 1] == 1) and c < size - 1 and grid[r, c + 1] == 0
        starts_down = (r == 0 or grid[r - 1, c] == 1) and r < size - 1 and grid[r + 1, c] == 0
        if starts_across or starts_down:
            numbers.append({COL: c + 1, ROW: size - r, LABEL: str(len(numbers) + 1)})
numbers_df = pd.DataFrame(numbers)

# Plot
plot = (
    ggplot(df, aes(x=COL, y=ROW, fill=CELL_TYPE))
    + geom_tile(color=INK_SOFT, size=0.4)
    + scale_fill_manual(values={"entry": ENTRY_FILL, "blocked": BLOCKED_FILL})
    + geom_text(
        data=numbers_df,
        mapping=aes(x=COL, y=ROW, label=LABEL),
        size=6,
        ha="left",
        va="top",
        nudge_x=-0.35,
        nudge_y=0.35,
        color=NUMBER_COLOR,
        inherit_aes=False,
    )
    + scale_x_continuous(breaks=[], expand=(0, 0))
    + scale_y_continuous(breaks=[], expand=(0, 0))
    + coord_fixed(ratio=1)
    + labs(title="crossword-basic · python · plotnine · anyplot.ai")
    + theme(
        figure_size=(6, 6),
        plot_title=element_text(size=13, ha="center", color=INK),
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

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in")
