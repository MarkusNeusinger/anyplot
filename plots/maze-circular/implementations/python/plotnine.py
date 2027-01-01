"""anyplot.ai
maze-circular: Circular Maze Puzzle
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-11-26
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    coord_fixed,
    element_rect,
    element_text,
    geom_point,
    geom_segment,
    geom_text,
    ggplot,
    labs,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_void,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GOAL_COLOR = "#009E73"  # Imprint palette position 1

# Columns of the segment and marker tables
X, Y, XEND, YEND = "x", "y", "xend", "yend"
LABEL = "label"

# Constants
SEED = 11
PAD = 10.4  # half-width of the square view; leaves room for START beside the entry

# Data: maze parameters, spanning-tree generation and wall segments (generated puzzle, no input table)
rng = np.random.default_rng(SEED)
difficulty = "medium"
sectors = [6, 12, 12, 24, 24, 24, 48]  # sectors per ring, inner to outer; ring i spans radius i+1 to i+2
n_rings = len(sectors)
r_goal, r_outer = 1.0, float(n_rings + 1)

# Graph of cells (ring, sector): a neighbour in the same ring over a radial wall, one in the ring inside over an arc piece
links = {(i, s): [] for i in range(n_rings) for s in range(sectors[i])}
for i in range(n_rings):
    for s in range(sectors[i]):
        nxt = (s + 1) % sectors[i]
        links[(i, s)].append(((i, nxt), ("r", i, nxt)))
        links[(i, nxt)].append(((i, s), ("r", i, nxt)))
        if i > 0:
            inner = (i - 1, s * sectors[i - 1] // sectors[i])
            links[(i, s)].append((inner, ("a", i, s)))
            links[inner].append(((i, s), ("a", i, s)))

# Randomized depth-first spanning tree: every cell is reached by exactly one route
open_walls = set()
visited = {(0, 0)}
stack = [(0, 0)]
while stack:
    free = [(cell, wall) for cell, wall in links[stack[-1]] if cell not in visited]
    if free:
        cell, wall = free[rng.integers(len(free))]
        open_walls.add(wall)
        visited.add(cell)
        stack.append(cell)
    else:
        stack.pop()

# One opening in the goal ring (a ring-1 cell) and one entry opening in the outer boundary (sector 0)
open_walls.add(("a", 0, int(rng.integers(sectors[0]))))
open_walls.add(("a", n_rings, 0))

# Wall segments: arc pieces at every ring boundary (goal ring and outer boundary included) and radial walls
segments = []
for i in range(n_rings + 1):
    n_sec = sectors[min(i, n_rings - 1)]
    n_sub = int(np.ceil(360 / n_sec / 1.5))
    for s in range(n_sec):
        if ("a", i, s) not in open_walls:
            t = 2 * np.pi * (s + np.arange(n_sub + 1) / n_sub) / n_sec
            r = i + r_goal
            for ta, tb in zip(t[:-1], t[1:], strict=True):
                segments.append((r * np.cos(ta), r * np.sin(ta), r * np.cos(tb), r * np.sin(tb)))
for i in range(n_rings):
    for s in range(sectors[i]):
        if ("r", i, s) not in open_walls:
            t = 2 * np.pi * s / sectors[i]
            r_in, r_out = i + r_goal, i + r_goal + 1
            segments.append((r_in * np.cos(t), r_in * np.sin(t), r_out * np.cos(t), r_out * np.sin(t)))
walls_df = pd.DataFrame(segments, columns=[X, Y, XEND, YEND])

# Entry marker: the label sits outside the boundary, beside the opening, and nothing is drawn across it
entry_angle = np.pi / sectors[-1]
entry_df = pd.DataFrame({X: [r_outer + 0.5], Y: [r_outer * np.sin(entry_angle)], LABEL: ["START"]})
goal_df = pd.DataFrame({X: [0.0], Y: [0.0], LABEL: ["GOAL"]})
caption_df = pd.DataFrame({X: [0.0], Y: [-(r_outer + 1.0)], LABEL: [f"{n_rings} rings · {difficulty}"]})

# Plot
plot = (
    ggplot()
    # All walls share one stroke width
    + geom_segment(data=walls_df, mapping=aes(x=X, y=Y, xend=XEND, yend=YEND), color=INK, size=0.9, lineend="round")
    # GOAL bullseye: soft glow ring behind the solid dot
    + geom_point(data=goal_df, mapping=aes(x=X, y=Y), color=GOAL_COLOR, size=9, alpha=0.18)
    + geom_point(data=goal_df, mapping=aes(x=X, y=Y), color=GOAL_COLOR, size=4)
    + geom_text(
        data=goal_df, mapping=aes(x=X, y=Y, label=LABEL), color=GOAL_COLOR, size=6, fontweight="bold", nudge_y=0.5
    )
    + geom_text(data=entry_df, mapping=aes(x=X, y=Y, label=LABEL), color=INK_SOFT, size=9, fontweight="bold", ha="left")
    + geom_text(data=caption_df, mapping=aes(x=X, y=Y, label=LABEL), color=INK_SOFT, size=7)
    + scale_x_continuous(limits=(-PAD, PAD), expand=(0, 0))
    + scale_y_continuous(limits=(-PAD, PAD), expand=(0, 0))
    + coord_fixed(ratio=1)
    + labs(title="maze-circular · python · plotnine · anyplot.ai")
    + theme_void()
    + theme(
        figure_size=(6, 6),
        plot_margin_top=0.03,
        plot_title=element_text(size=12, ha="center", weight="bold", color=INK),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in")
