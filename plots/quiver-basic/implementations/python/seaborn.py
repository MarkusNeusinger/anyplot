"""anyplot.ai
quiver-basic: Basic Quiver Plot
Library: seaborn 0.13.2 | Python 3.13.14
Quality: pending | Updated: 2026-07-24
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Polygon


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette (canonical order) and the single-polarity ramp for marks (arrows are lines and heads on the page)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_MARKS)

sns.set_theme(
    style="ticks",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.edgecolor": INK_SOFT,
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": INK_SOFT,
        "ytick.color": INK_SOFT,
        "grid.color": INK,
        "grid.alpha": 0.10,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Constants
FILL_SPACING = 0.85  # longest arrow as a share of the grid spacing, so arrows stay out of their neighbors
HEAD_RATIO = 0.32  # head length as a share of the arrow length
HEAD_MIN = 0.28  # shortest head as a share of the grid spacing, so weak arrows still show a direction
HEAD_HALF_ANGLE = 0.45  # radians

# Columns
EAST = "Distance East (km)"  # role: x
NORTH = "Distance North (km)"  # role: y
EAST_SPEED = "Eastward current (m/s)"  # role: u
NORTH_SPEED = "Northward current (m/s)"  # role: v
SPEED = "Current Speed (m/s)"  # role: extra
ARROW = "arrow"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("currents.csv")
# Idealized ocean eddy on a 20x20 grid: u = -0.05 * y, v = 0.05 * x
grid_km = np.linspace(-30, 30, 20)
east_grid, north_grid = np.meshgrid(grid_km, grid_km)
df = pd.DataFrame(
    {
        EAST: east_grid.ravel(),
        NORTH: north_grid.ravel(),
        EAST_SPEED: -0.05 * north_grid.ravel(),
        NORTH_SPEED: 0.05 * east_grid.ravel(),
    }
)

# Plot
df = df.dropna().reset_index(drop=True)
df[SPEED] = np.hypot(df[EAST_SPEED], df[NORTH_SPEED])
df = df[df[SPEED] > 0].reset_index(drop=True)
df[ARROW] = df.index

# One length scale for the whole field: arrow length is proportional to speed
steps = np.diff(np.unique(df[EAST]))
spacing = steps.min() if len(steps) else 1.0
speed_max = df[SPEED].max()
arrow_scale = FILL_SPACING * spacing / speed_max
tip_x = df[EAST] + arrow_scale * df[EAST_SPEED]
tip_y = df[NORTH] + arrow_scale * df[NORTH_SPEED]
norm = plt.Normalize(0, speed_max)

# Shafts: one two-point line per arrow for seaborn's continuous-hue lineplot
shafts = pd.concat(
    [
        pd.DataFrame({EAST: df[EAST], NORTH: df[NORTH], SPEED: df[SPEED], ARROW: df[ARROW]}),
        pd.DataFrame({EAST: tip_x, NORTH: tip_y, SPEED: df[SPEED], ARROW: df[ARROW]}),
    ],
    ignore_index=True,
)

# Heads: filled triangles at each tip, colored from the same normalization
heads = []
for i in range(len(df)):
    angle = np.arctan2(df[NORTH_SPEED][i], df[EAST_SPEED][i])
    head_length = max(HEAD_RATIO * df[SPEED][i] * arrow_scale, HEAD_MIN * spacing)
    half_width = head_length * np.tan(HEAD_HALF_ANGLE)
    base_x = tip_x[i] - head_length * np.cos(angle)
    base_y = tip_y[i] - head_length * np.sin(angle)
    left = (base_x - half_width * np.sin(angle), base_y + half_width * np.cos(angle))
    right = (base_x + half_width * np.sin(angle), base_y - half_width * np.cos(angle))
    heads.append(
        Polygon([(tip_x[i], tip_y[i]), left, right], closed=True, fc=imprint_seq(norm(df[SPEED][i])), ec="none")
    )

# Square canvas: the vector field has no preferred horizontal axis and keeps equal scales
fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)

sns.lineplot(
    data=shafts,
    x=EAST,
    y=NORTH,
    hue=SPEED,
    hue_norm=(0, speed_max),
    units=ARROW,
    estimator=None,
    sort=False,
    palette=imprint_seq,
    linewidth=1.6,
    legend=False,
    ax=ax,
)
for head in heads:
    ax.add_patch(head)

# Colorbar names the encoded quantity
sm = plt.cm.ScalarMappable(cmap=imprint_seq, norm=norm)
sm.set_array([])
cbar = plt.colorbar(sm, ax=ax, shrink=0.8, pad=0.02)
cbar.set_label(SPEED, fontsize=10, color=INK)
cbar.ax.tick_params(labelsize=8, colors=INK_SOFT)
cbar.outline.set_edgecolor(INK_SOFT)

# Style
ax.set_title("quiver-basic · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.set_xlabel(EAST, fontsize=10)
ax.set_ylabel(NORTH, fontsize=10)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
ax.set_aspect("equal")
ax.grid(True, alpha=0.10, linewidth=0.8)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.set_xlim(df[EAST].min() - spacing, df[EAST].max() + spacing)
ax.set_ylim(df[NORTH].min() - spacing, df[NORTH].max() + spacing)

# Save
plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
