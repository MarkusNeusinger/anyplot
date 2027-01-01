"""anyplot.ai
maze-circular: Circular Maze Puzzle
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-26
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

BRAND = "#009E73"  # Imprint palette position 1 — START marker
ACCENT = "#C475FD"  # Imprint palette position 2 — GOAL marker

# Columns of the wall table: every wall is one polyline, its points in order
X = "x"  # role: extra
Y = "y"  # role: extra
WALL = "wall"  # role: extra
LW = "lw"  # role: extra

# Constants
SEED = 42
SECTORS = [6, 12, 12, 24, 24, 24, 24]  # sectors in rings 1..7, counted from the center
CENTER_RADIUS = 1.6  # the goal ring
RING_WIDTH = 1.0
THIN, HEAVY = 1.5, 3.0  # interior walls share one thickness; only the outer circle is heavier

# Data: the maze is generated from the constants above; replace the block to change the puzzle
rng = np.random.default_rng(SEED)
num_rings = len(SECTORS)
radius = [CENTER_RADIUS + r * RING_WIDTH for r in range(num_rings + 1)]  # radius[r] = outer circle of ring r

# Neighbors: around each ring, and between rings (inner sector s borders outer sectors s*k .. s*k+k-1)
neighbors = {(r, s): [] for r in range(num_rings) for s in range(SECTORS[r])}
for r in range(num_rings):
    for s in range(SECTORS[r]):
        neighbors[(r, s)].append((r, (s + 1) % SECTORS[r]))
        neighbors[(r, (s + 1) % SECTORS[r])].append((r, s))
        if r > 0:
            parent = (r - 1, s * SECTORS[r - 1] // SECTORS[r])
            neighbors[(r, s)].append(parent)
            neighbors[parent].append((r, s))

# Depth-first spanning tree over the ring cells: one route between any two cells
start_cell = (num_rings - 1, 0)  # the cell behind the entry opening
passages = set()
visited = {start_cell}
stack = [start_cell]
while stack:
    current = stack[-1]
    options = [n for n in neighbors[current] if n not in visited]
    if options:
        nxt = options[rng.integers(len(options))]
        visited.add(nxt)
        passages.add(frozenset((current, nxt)))
        stack.append(nxt)
    else:
        stack.pop()

# The goal ring opens to exactly one cell of ring 1, so the goal is a dead end
goal_door = int(rng.integers(SECTORS[0]))


def angle(fraction):
    return 2 * np.pi * fraction - np.pi / 2


def arc_points(r, f0, f1):
    t = angle(np.linspace(f0, f1, max(8, int(120 * (f1 - f0))) + 1))
    return list(zip(r * np.cos(t), r * np.sin(t), strict=True))


walls = []  # (points, thickness)

# Circles: a wall span lies on a circle wherever no passage crosses it; neighboring spans merge
# into one unbroken line
walls = []  # (points, thickness)
for r in range(num_rings):
    n = SECTORS[r]
    closed = []
    for s in range(n):
        if r == 0:
            closed.append(s != goal_door)  # the goal ring's line, one opening
        else:
            parent = (r - 1, s * SECTORS[r - 1] // SECTORS[r])
            closed.append(frozenset(((r, s), parent)) not in passages)
    gap = closed.index(False)
    run_start, run_len = 0, 0
    for k in range(1, n + 1):
        if closed[(gap + k) % n]:
            if run_len == 0:
                run_start = k
            run_len += 1
        if run_len and (k == n or not closed[(gap + k) % n]):
            f0 = (gap + run_start) / n
            walls.append((arc_points(radius[r], f0, f0 + run_len / n), THIN))
            run_len = 0

# The outer circle, heavy, open only at the entry (sector 0 of the outermost ring)
n_out = SECTORS[-1]
walls.append((arc_points(radius[-1], 1 / n_out, 1.0), HEAVY))

# Radial walls between neighboring sectors of a ring, wherever no passage joins them
for r in range(num_rings):
    n = SECTORS[r]
    r_in = radius[r]
    r_out = radius[r + 1]
    for s in range(n):
        if frozenset(((r, s), (r, (s + 1) % n))) not in passages:
            t = angle((s + 1) / n)
            walls.append(([(r_in * np.cos(t), r_in * np.sin(t)), (r_out * np.cos(t), r_out * np.sin(t))], THIN))

df = pd.DataFrame([{WALL: i, X: x, Y: y, LW: lw} for i, (pts, lw) in enumerate(walls) for x, y in pts])

# Plot
outer_r = radius[-1]
entry_t = angle(0.5 / n_out)
df_markers = pd.DataFrame(
    {
        X: [(outer_r + 0.8) * np.cos(entry_t), 0],
        Y: [(outer_r + 0.8) * np.sin(entry_t), 0],
        "label": ["START", "GOAL"],
        "color": [BRAND, ACCENT],
        "info": ["Entry — opening in the outer circle", f"Reach the center through {num_rings} rings"],
    }
)

plot_radius = outer_r + 1.5
plot = (
    ggplot()
    + geom_path(
        aes(x=X, y=Y, group=WALL, size=LW), data=df, color=INK, show_legend=False, tooltips="none", lineend="round"
    )
    + scale_size_identity()
    + geom_text(
        aes(x=X, y=Y, label="label", color="color"),
        data=df_markers,
        size=7,
        fontface="bold",
        show_legend=False,
        tooltips=layer_tooltips().line("@label").line("@info"),
    )
    + scale_color_identity()
    + coord_fixed(ratio=1, xlim=(-plot_radius, plot_radius), ylim=(-plot_radius, plot_radius))
    + theme_void()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(size=16, color=INK, hjust=0.5),
        plot_margin=[40, 40, 40, 40],
    )
    + labs(title="maze-circular · python · letsplot · anyplot.ai")
    + ggtb()
)

# Paint the whole square canvas: coord_fixed leaves the sides transparent
plot = gggrid([plot]) + ggsize(600, 600) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
