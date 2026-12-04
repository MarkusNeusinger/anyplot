""" anyplot.ai
ternary-basic: Basic Ternary Plot
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 83/100 | Updated: 2026-12-04
"""

import os
import sys


if sys.path and (sys.path[0] == "" or sys.path[0].endswith("/python")):
    sys.path.pop(0)

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: position 1 (brand green) colors the single series
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
GRID_STEP = 20  # grid lines and edge scale numbers every 20 % of the total
SQRT3_2 = np.sqrt(3) / 2  # height of the unit equilateral triangle


def to_xy(a, b, c):
    """Ternary parts (a at the top vertex, b bottom-left, c bottom-right) to Cartesian."""
    total = a + b + c
    return 0.5 * (2 * c + a) / total, SQRT3_2 * a / total


# Columns: set these to your table's column names
SAND = "Sand (%)"  # role: component_a
SILT = "Silt (%)"  # role: component_b
CLAY = "Clay (%)"  # role: component_c

# Data: replace this block with your own table, for example df = pd.read_csv("soil.csv")
# Soil composition samples (sand, silt, clay summing to 100 %)
np.random.seed(42)
raw = np.random.dirichlet([1, 1, 1], 60) * 100
df = pd.DataFrame({SAND: raw[:, 0], SILT: raw[:, 1], CLAY: raw[:, 2]})

# Plot: reads only df and the constants above
x_points, y_points = to_xy(df[SAND], df[SILT], df[CLAY])
levels = np.arange(GRID_STEP, 100, GRID_STEP)
ticks = np.arange(0, 101, GRID_STEP)

fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
fig.subplots_adjust(left=0.01, right=0.99, bottom=0.01, top=0.93)
ax.set_facecolor(PAGE_BG)

# Triangle outline
ax.plot(*to_xy(*np.array([[1, 0, 0], [0, 1, 0], [0, 0, 1], [1, 0, 0]]).T), color=INK_SOFT, linewidth=1.5)

# Grid: each set runs parallel to the side opposite its component's vertex
for level in levels / 100:
    for start, end in (
        ((level, 1 - level, 0), (level, 0, 1 - level)),  # constant sand
        ((1 - level, level, 0), (0, level, 1 - level)),  # constant silt
        ((1 - level, 0, level), (0, 1 - level, level)),  # constant clay
    ):
        (x1, y1), (x2, y2) = to_xy(*start), to_xy(*end)
        ax.plot([x1, x2], [y1, y2], color=INK, alpha=0.15, linewidth=0.8, linestyle="--")

# Edge scale numbers: each scale increases toward its component's vertex
for frac in ticks / 100:
    x, y = to_xy(frac, 1 - frac, 0)  # sand up the left edge
    ax.text(x - 0.04, y, f"{frac * 100:.0f}", fontsize=11, ha="right", va="center", color=INK_SOFT)
    x, y = to_xy(0, frac, 1 - frac)  # silt leftward along the base
    ax.text(x, y - 0.035, f"{frac * 100:.0f}", fontsize=11, ha="center", va="top", color=INK_SOFT)
    x, y = to_xy(1 - frac, 0, frac)  # clay down the right edge
    ax.text(x + 0.04, y, f"{frac * 100:.0f}", fontsize=11, ha="left", va="center", color=INK_SOFT)

# Data points
ax.scatter(x_points, y_points, s=130, color=IMPRINT_PALETTE[0], alpha=0.75, edgecolors=PAGE_BG, linewidth=0.8, zorder=5)

# Vertex labels name the component that is 100 % there
ax.text(0.5, SQRT3_2 + 0.05, SAND, fontsize=18, ha="center", va="bottom", fontweight="bold", color=INK)
ax.text(0, -0.12, SILT, fontsize=18, ha="center", va="top", fontweight="bold", color=INK)
ax.text(1, -0.12, CLAY, fontsize=18, ha="center", va="top", fontweight="bold", color=INK)

ax.set_title("ternary-basic · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=6)

ax.set_aspect("equal")
ax.axis("off")
ax.set_xlim(-0.14, 1.14)
ax.set_ylim(-0.2, 1.0)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
