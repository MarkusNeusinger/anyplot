""" anyplot.ai
maze-circular: Circular Maze Puzzle
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 86/100 | Updated: 2026-12-04
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"

# Imprint palette: entry takes position 1, the goal position 2
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

sns.set_theme(style="white", rc={"figure.facecolor": PAGE_BG, "axes.facecolor": PAGE_BG, "text.color": INK})

# Constants
INTERIOR = "interior"  # kind of an inner wall
FRAME = "frame"  # kind of the heavier outer boundary
ENTRY = "Entry"
GOAL = "Goal"

# Columns: one row per wall vertex
X = "x"  # role: extra
Y = "y"  # role: extra
WALL = "wall"  # role: extra
KIND = "kind"  # role: extra

# Data: a seeded circular maze; df holds the vertices of every wall polyline
SEED = 42
RINGS = 7
SECTORS = 12
INNER_R = 0.18
OUTER_R = 1.0
ENTRY_SECTOR = 0

rng = np.random.default_rng(SEED)
ring_w = (OUTER_R - INNER_R) / RINGS
sector_angle = 2 * np.pi / SECTORS

# Every wall that could stand: an arc between ring k and ring k+1 (the center is ring 0),
# or a spoke between two neighbouring sectors of ring k
candidates = []
for k in range(RINGS):
    for s in range(SECTORS):
        inner_cell = 0 if k == 0 else 1 + (k - 1) * SECTORS + s
        candidates.append(("arc", k, s, inner_cell, 1 + k * SECTORS + s))
for k in range(1, RINGS + 1):
    for s in range(SECTORS):
        candidates.append(("spoke", k, s, 1 + (k - 1) * SECTORS + s, 1 + (k - 1) * SECTORS + (s + 1) % SECTORS))

# Randomised Kruskal: a wall falls when it joins two separate regions, giving one route between any two cells
region = np.arange(1 + RINGS * SECTORS)
passages = set()
for i in rng.permutation(len(candidates)):
    kind, k, s, a, b = candidates[i]
    if region[a] != region[b]:
        region[region == region[b]] = region[a]
        passages.add((kind, k, s))

pieces = []
for kind, k, s, _, _ in candidates:
    if (kind, k, s) in passages:
        continue
    if kind == "arc":
        theta = np.linspace(s, s + 1, 16) * sector_angle
        radius = np.full_like(theta, INNER_R + k * ring_w)
    else:
        theta = np.full(2, (s + 1) * sector_angle)
        radius = INNER_R + np.array([k - 1, k]) * ring_w
    pieces.append(
        pd.DataFrame({X: radius * np.cos(theta), Y: radius * np.sin(theta), WALL: len(pieces), KIND: INTERIOR})
    )

# Outer boundary: every sector but the entry sector
theta = (ENTRY_SECTOR + np.linspace(1, SECTORS, 240)) * sector_angle
pieces.append(pd.DataFrame({X: OUTER_R * np.cos(theta), Y: OUTER_R * np.sin(theta), WALL: len(pieces), KIND: FRAME}))
df = pd.concat(pieces, ignore_index=True)

# Plot
fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_aspect("equal")

for kind, width in ((INTERIOR, 2.0), (FRAME, 3.4)):
    sns.lineplot(
        data=df[df[KIND] == kind],
        x=X,
        y=Y,
        units=WALL,
        estimator=None,
        sort=False,
        color=INK,
        linewidth=width,
        solid_capstyle="round",
        ax=ax,
    )

# Entry dot outside the opening, goal star in the center disc
entry_angle = (ENTRY_SECTOR + 0.5) * sector_angle
marks = pd.DataFrame(
    {
        X: [(OUTER_R + 0.09) * np.cos(entry_angle), 0.0],
        Y: [(OUTER_R + 0.09) * np.sin(entry_angle), 0.0],
        "mark": [ENTRY, GOAL],
    }
)
sns.scatterplot(
    data=marks,
    x=X,
    y=Y,
    hue="mark",
    style="mark",
    size="mark",
    palette={ENTRY: IMPRINT_PALETTE[0], GOAL: IMPRINT_PALETTE[1]},
    markers={ENTRY: "o", GOAL: "*"},
    sizes={ENTRY: 150, GOAL: 650},
    edgecolor=INK,
    linewidth=0.8,
    legend=False,
    zorder=5,
    ax=ax,
)
ax.annotate(
    "START",
    xy=(marks[X][0], marks[Y][0]),
    xytext=(11, 0),
    textcoords="offset points",
    ha="left",
    va="center",
    fontsize=9,
    fontweight="bold",
    color=INK,
)

# Style
margin = OUTER_R + 0.38
ax.set_xlim(-margin, margin)
ax.set_ylim(-margin, margin)
ax.set_xlabel("")
ax.set_ylabel("")
ax.set_xticks([])
ax.set_yticks([])
sns.despine(ax=ax, left=True, bottom=True)
ax.set_title("maze-circular · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=10)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
