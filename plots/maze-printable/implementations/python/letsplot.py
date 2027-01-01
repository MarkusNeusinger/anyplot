"""anyplot.ai
maze-printable: Printable Maze Puzzle
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-22
"""

import os

import numpy as np
import pandas as pd
from lets_plot import *


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"

# Constants
CELLS_WIDE = 25
CELLS_HIGH = 25
SEED = 42
GAP_SHARE = 0.0165  # clear space between a letter and the outer wall, as a share of the maze height
LETTER_SHARE = 0.0275  # room for the letter height
PAD_SHARE = 0.002

# Columns
XMIN = "xmin"  # role: extra
XMAX = "xmax"  # role: extra
YMIN = "ymin"  # role: extra
YMAX = "ymax"  # role: extra

# Data
rng = np.random.default_rng(SEED)
grid_rows, grid_cols = 2 * CELLS_HIGH + 1, 2 * CELLS_WIDE + 1
maze = np.ones((grid_rows, grid_cols), dtype=int)  # 1 = wall, 0 = passage
visited = np.zeros((CELLS_HIGH, CELLS_WIDE), dtype=bool)

# Iterative depth-first carving: exactly one route between any two cells
stack = [(0, 0)]
visited[0, 0] = True
maze[1, 1] = 0
for_directions = [(0, 1), (1, 0), (0, -1), (-1, 0)]
while stack:
    cy, cx = stack[-1]
    options = [
        (cy + dy, cx + dx, dy, dx)
        for dy, dx in for_directions
        if 0 <= cy + dy < CELLS_HIGH and 0 <= cx + dx < CELLS_WIDE and not visited[cy + dy, cx + dx]
    ]
    if options:
        ny, nx, dy, dx = options[rng.integers(len(options))]
        visited[ny, nx] = True
        maze[2 * cy + 1 + dy, 2 * cx + 1 + dx] = 0
        maze[2 * ny + 1, 2 * nx + 1] = 0
        stack.append((ny, nx))
    else:
        stack.pop()

# Entrance in the top wall above the first cell, exit in the bottom wall below the last cell
maze[0, 1] = 0
maze[grid_rows - 1, grid_cols - 2] = 0

wall_rows, wall_cols = np.nonzero(maze == 1)
df = pd.DataFrame({XMIN: wall_cols, XMAX: wall_cols + 1, YMIN: grid_rows - wall_rows - 1, YMAX: grid_rows - wall_rows})

# Plot
# S and G stand outside the outer wall, centered on the openings, with a fixed clear gap
gap = GAP_SHARE * grid_rows
pad = PAD_SHARE * grid_rows
room = LETTER_SHARE * grid_rows
top = df[YMAX].max() + gap
bottom = df[YMIN].min() - gap
start = pd.DataFrame({"x": [1.5], "y": [top], "label": ["S"]})  # centered on the entrance column
goal = pd.DataFrame({"x": [grid_cols - 1.5], "y": [bottom], "label": ["G"]})  # centered on the exit column
lo_x = df[XMIN].min() - gap - room - pad
hi_x = df[XMAX].max() + gap + room + pad
plot = (
    ggplot()
    + geom_rect(aes(xmin=XMIN, xmax=XMAX, ymin=YMIN, ymax=YMAX), data=df, fill=INK, color=INK, size=0.3)
    + geom_text(aes(x="x", y="y", label="label"), data=start, size=9, fontface="bold", color=INK, vjust=0)
    + geom_text(aes(x="x", y="y", label="label"), data=goal, size=9, fontface="bold", color=INK, vjust=1)
    + coord_fixed(ratio=1, xlim=(lo_x, hi_x), ylim=(bottom - room - pad, top + room + pad))
    + theme_void()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(size=14, hjust=0.5, color=INK),
        plot_margin=[15, 15, 15, 15],
    )
    + labs(title="maze-printable · python · letsplot · anyplot.ai")
)
# A fixed aspect leaves the canvas sides transparent; the one-panel grid paints the whole canvas
plot = gggrid([plot]) + ggsize(600, 600) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

# Save
ggsave(plot, f"plot-{THEME}.png", scale=4)
ggsave(plot, f"plot-{THEME}.html")
