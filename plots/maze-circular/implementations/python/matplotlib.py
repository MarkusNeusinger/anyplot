"""anyplot.ai
maze-circular: Circular Maze Puzzle
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: pending | Updated: 2026-11-26
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.collections import LineCollection
from matplotlib.patches import Wedge


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"

GOAL_COLOR = "#009E73"  # Imprint palette position 1
ENTRY_COLOR = "#C475FD"  # Imprint palette position 2

# Constants
SEED = 13
SECTORS = [8, 16, 16, 32, 32, 32]  # sectors per ring, innermost first
INNER_RADIUS = 0.5
RING_WIDTH = 0.25
SIDE, INWARD, GOAL, ENTRY = "side", "inward", "goal", "entry"  # values of the kind column

# Columns of the opening table
RING = "ring"  # role: rings
SECTOR = "sector"  # role: difficulty
KIND = "kind"  # role: seed

# Data: a random spanning tree over the cells leaves exactly one route between any two cells
rings = len(SECTORS)
first = np.concatenate([[0], np.cumsum(SECTORS)])  # index of the first cell of each ring
rng = np.random.default_rng(SEED)

candidates = []  # (cell a, cell b, opening row) for every wall that may open
for r in range(rings):
    for s in range(SECTORS[r]):
        a = first[r] + s
        candidates.append((a, first[r] + (s + 1) % SECTORS[r], (r, s, SIDE)))
        if r > 0:  # each cell touches exactly one cell of the ring inside it
            candidates.append((a, first[r - 1] + s * SECTORS[r - 1] // SECTORS[r], (r, s, INWARD)))

component = list(range(first[-1]))
rows = []
for i in rng.permutation(len(candidates)):
    a, b, row = candidates[i]
    if component[a] != component[b]:
        old = component[b]
        component = [component[a] if c == old else c for c in component]
        rows.append(row)

rows.append((0, int(rng.integers(SECTORS[0])), GOAL))  # the only opening of the goal ring
rows.append((rings - 1, 3 * SECTORS[-1] // 4, ENTRY))  # opening in the outer boundary, at the bottom
df = pd.DataFrame(rows, columns=[RING, SECTOR, KIND])

# Plot: square canvas, ideal for a circular maze
outer_r = INNER_RADIUS + rings * RING_WIDTH
margin = outer_r * 1.22
fine = SECTORS[-1]  # angle unit: one sector of the finest ring

open_side = set(zip(df[RING][df[KIND] == SIDE], df[SECTOR][df[KIND] == SIDE], strict=True))
open_inward = set(zip(df[RING][df[KIND] == INWARD], df[SECTOR][df[KIND] == INWARD], strict=True))
open_inward |= set(zip(df[RING][df[KIND] == GOAL], df[SECTOR][df[KIND] == GOAL], strict=True))
open_outward = set(zip(df[RING][df[KIND] == ENTRY], df[SECTOR][df[KIND] == ENTRY], strict=True))

fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
ax.set_aspect("equal")
ax.set_xlim(-margin, margin)
ax.set_ylim(-margin, margin)
ax.axis("off")

wall_width = 2.5

# Fill corridor area with ELEVATED_BG to separate the maze from the page
ax.add_patch(plt.Circle((0, 0), outer_r, facecolor=ELEVATED_BG, edgecolor="none", zorder=1))

# Alternating ring fills for a subtle depth cue
for r in range(0, rings, 2):
    r_outer = INNER_RADIUS + (r + 1) * RING_WIDTH
    ax.add_patch(
        Wedge((0, 0), r_outer, 0, 360, width=RING_WIDTH, facecolor=INK, edgecolor="none", alpha=0.05, zorder=2)
    )

# Ring walls: one arc piece per sector of the ring outside the boundary, missing where that sector opens inward
walls = []
for r in range(rings + 1):
    k = min(r, rings - 1)  # ring whose sectors cut the boundary at radius INNER_RADIUS + r * RING_WIDTH
    n = SECTORS[k]
    radius = INNER_RADIUS + r * RING_WIDTH
    for s in range(n):
        if r == rings:
            opened = (k, s) in open_outward
        else:
            opened = (k, s) in open_inward
        if opened:
            continue
        theta = np.radians(np.linspace(s, s + 1, 12) * 360 / n)
        walls.append(np.column_stack([radius * np.cos(theta), radius * np.sin(theta)]))

# Radial walls: between a cell and its clockwise neighbour unless the wall between them is open
for r in range(rings):
    r_in = INNER_RADIUS + r * RING_WIDTH
    for s in range(SECTORS[r]):
        if (r, s) not in open_side:
            angle = np.radians((s + 1) * 360 / SECTORS[r])
            walls.append(
                np.array(
                    [
                        [r_in * np.cos(angle), r_in * np.sin(angle)],
                        [(r_in + RING_WIDTH) * np.cos(angle), (r_in + RING_WIDTH) * np.sin(angle)],
                    ]
                )
            )

ax.add_collection(LineCollection(walls, colors=INK, linewidths=wall_width, capstyle="round", zorder=4))

# Goal at the center
ax.add_patch(plt.Circle((0, 0), INNER_RADIUS * 0.65, facecolor=GOAL_COLOR, edgecolor=INK, linewidth=2, zorder=6))
ax.text(0, 0, "GOAL", ha="center", va="center", fontsize=8, fontweight="bold", color="white", zorder=7)

# Entry: START in ink outside the boundary, a lavender arrow between it and the opening pointing inward
entry_sector = int(df[SECTOR][df[KIND] == ENTRY].iloc[0])
entry_angle = np.radians((entry_sector + 0.5) * 360 / fine)
direction = np.array([np.cos(entry_angle), np.sin(entry_angle)])
ax.annotate(
    "",
    xy=(outer_r + 0.04) * direction,
    xytext=(outer_r + 0.26) * direction,
    arrowprops={
        "arrowstyle": "-|>",
        "color": ENTRY_COLOR,
        "linewidth": 2.5,
        "mutation_scale": 14,
        "shrinkA": 0,
        "shrinkB": 0,
    },
    zorder=7,
)
ax.text(
    *((outer_r + 0.36) * direction),
    "START",
    ha="center",
    va="center",
    fontsize=9,
    fontweight="bold",
    color=INK,
    zorder=7,
)

# Style
ax.set_title("maze-circular · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=15)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
