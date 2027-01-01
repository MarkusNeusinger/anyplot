""" anyplot.ai
maze-circular: Circular Maze Puzzle
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 84/100 | Updated: 2027-01-01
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

# Columns of the wall-segment and marker tables
X, Y, XEND, YEND = "x", "y", "xend", "yend"
LABEL = "label"

# Data: maze parameters, DFS spanning tree over the cells and wall segments (generated puzzle, no input table)
np.random.seed(42)
difficulty = "medium"
sectors = [1, 6, 12, 12, 24, 24, 24, 48]  # cells per ring; ring 0 is the goal cell
n_rings = len(sectors) - 1
outer_radius = 7.6
ring_width = outer_radius / (n_rings + 1.6)
# radius of the boundary circle inside ring r (r = 1..n_rings); the last entry is the outer circle
radii = [0.0] + [ring_width * (1.6 + r - 1) for r in range(1, n_rings + 2)]

# Every cell pair that shares a wall: a radial wall inside a ring, or an arc piece between two rings
neighbors = {(r, s): [] for r in range(n_rings + 1) for s in range(sectors[r])}
for r in range(1, n_rings + 1):
    for s in range(sectors[r]):
        inner = (r - 1, s * sectors[r - 1] // sectors[r])
        neighbors[(r, s)].append(((r, s), inner, ("arc", r, s)))
        neighbors[inner].append((inner, (r, s), ("arc", r, s)))
        nxt = (r, (s + 1) % sectors[r])
        neighbors[(r, s)].append(((r, s), nxt, ("radial", r, (s + 1) % sectors[r])))
        neighbors[nxt].append((nxt, (r, s), ("radial", r, (s + 1) % sectors[r])))

# Randomised depth-first search from the goal: each tree edge opens exactly one wall piece
visited = {(0, 0)}
stack = [(0, 0)]
open_walls = set()
while stack:
    options = [(b, wall) for _, b, wall in neighbors[stack[-1]] if b not in visited]
    if options:
        cell, wall = options[np.random.randint(len(options))]
        open_walls.add(wall)
        visited.add(cell)
        stack.append(cell)
    else:
        stack.pop()

# Entry: the outer circle is open along the whole outer cell at angle 0
entry_sector = 0

# Wall segments: arc pieces on every circle, radial walls inside the rings
segments = []
for r in range(1, n_rings + 2):
    n_sec = sectors[min(r, n_rings)]
    for s in range(n_sec):
        if r == n_rings + 1 and s == entry_sector:
            continue
        if r <= n_rings and ("arc", r, s) in open_walls:
            continue
        t1, t2 = 2 * np.pi * s / n_sec, 2 * np.pi * (s + 1) / n_sec
        n_sub = max(2, int((t2 - t1) * radii[r] / 0.15))
        for j in range(n_sub):
            ta, tb = t1 + (t2 - t1) * j / n_sub, t1 + (t2 - t1) * (j + 1) / n_sub
            segments.append(
                {
                    X: radii[r] * np.cos(ta),
                    Y: radii[r] * np.sin(ta),
                    XEND: radii[r] * np.cos(tb),
                    YEND: radii[r] * np.sin(tb),
                }
            )
for r in range(1, n_rings + 1):
    for s in range(sectors[r]):
        if ("radial", r, s) not in open_walls:
            t = 2 * np.pi * s / sectors[r]
            segments.append(
                {
                    X: radii[r] * np.cos(t),
                    Y: radii[r] * np.sin(t),
                    XEND: radii[r + 1] * np.cos(t),
                    YEND: radii[r + 1] * np.sin(t),
                }
            )
df = pd.DataFrame(segments)

# Entry and goal markers
entry_angle_mid = 2 * np.pi * (entry_sector + 0.5) / sectors[n_rings]
entry_df = pd.DataFrame({X: [outer_radius + 0.3], Y: [outer_radius * np.sin(entry_angle_mid)], LABEL: ["START"]})
goal_df = pd.DataFrame({X: [0.0], Y: [0.0], LABEL: ["GOAL"]})

# Difficulty caption below the maze
caption_df = pd.DataFrame({X: [0.0], Y: [-(outer_radius + 0.85)], LABEL: [f"{n_rings} rings · {difficulty}"]})

# Plot
half_extent = 9.65
plot = (
    ggplot()
    + geom_segment(data=df, mapping=aes(x=X, y=Y, xend=XEND, yend=YEND), color=INK, size=0.9, lineend="round")
    # GOAL bullseye: soft glow ring behind the solid dot
    + geom_point(data=goal_df, mapping=aes(x=X, y=Y), color=GOAL_COLOR, size=11, alpha=0.18)
    + geom_point(data=goal_df, mapping=aes(x=X, y=Y), color=GOAL_COLOR, size=5)
    + geom_text(
        data=goal_df, mapping=aes(x=X, y=Y, label=LABEL), color=GOAL_COLOR, size=9, fontweight="bold", nudge_y=0.85
    )
    + geom_text(data=entry_df, mapping=aes(x=X, y=Y, label=LABEL), color=INK_SOFT, size=9, fontweight="bold", ha="left")
    + geom_text(data=caption_df, mapping=aes(x=X, y=Y, label=LABEL), color=INK_SOFT, size=7)
    + scale_x_continuous(limits=(-half_extent, half_extent), expand=(0, 0))
    + scale_y_continuous(limits=(-half_extent, half_extent), expand=(0, 0))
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
