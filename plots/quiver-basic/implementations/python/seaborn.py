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
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import Polygon


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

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

# Imprint sequential ramp for marks (colored lines and arrowheads on the page)
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_MARKS)

# Constants
LONGEST_SHARE = 0.85  # longest arrow as a share of the grid spacing (one scale for the field)
HEAD_SHARE = 0.32  # head length as a share of an arrow's own length
MIN_HEAD_SHARE = 0.24  # head length floor as a share of the grid spacing, so every head reads
HEAD_HALF_ANGLE = 0.55  # radians

# Columns: set these to your table's column names
EAST = "Distance East (km)"  # role: x
NORTH = "Distance North (km)"  # role: y
U_EAST = "East velocity (m/s)"  # role: u
V_NORTH = "North velocity (m/s)"  # role: v
SPEED = "Current Speed (m/s)"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("currents.csv")
grid_size = 20
axis_km = np.linspace(-30, 30, grid_size)
east_grid, north_grid = np.meshgrid(axis_km, axis_km)
df = pd.DataFrame({EAST: east_grid.ravel(), NORTH: north_grid.ravel()})
# Idealized ocean eddy: counter-clockwise rotation, speed grows with distance from the center
df[U_EAST] = -0.05 * df[NORTH]
df[V_NORTH] = 0.05 * df[EAST]

# Plot: reads only df and the constants above
df[SPEED] = np.hypot(df[U_EAST], df[V_NORTH])
spacing = np.diff(np.sort(df[EAST].dropna().unique())).min()
# One constant factor for the whole field keeps arrow length proportional to speed
arrow_scale = LONGEST_SHARE * spacing / df[SPEED].max()
speed_norm = Normalize(0, df[SPEED].max())

# Shafts: two rows per arrow (tail, tip) for sns.lineplot, one hue-mapped line per arrow
tails = df[[EAST, NORTH, SPEED]].assign(arrow=df.index, order=0)
tips = tails.assign(order=1)
tips[EAST] = df[EAST] + arrow_scale * df[U_EAST]
tips[NORTH] = df[NORTH] + arrow_scale * df[V_NORTH]
shafts = pd.concat([tails, tips], ignore_index=True).sort_values(["arrow", "order"])

# Heads: filled triangles at each tip, colored like their shaft
min_head = MIN_HEAD_SHARE * spacing
head_patches = []
for tip_x, tip_y, u_i, v_i, speed in zip(tips[EAST], tips[NORTH], df[U_EAST], df[V_NORTH], df[SPEED], strict=True):
    angle = np.arctan2(v_i, u_i)
    head_length = max(HEAD_SHARE * speed * arrow_scale, min_head)
    half_width = head_length * np.tan(HEAD_HALF_ANGLE)
    base_x = tip_x - head_length * np.cos(angle)
    base_y = tip_y - head_length * np.sin(angle)
    left = (base_x - half_width * np.sin(angle), base_y + half_width * np.cos(angle))
    right = (base_x + half_width * np.sin(angle), base_y - half_width * np.cos(angle))
    head_patches.append(
        Polygon([(tip_x, tip_y), left, right], closed=True, facecolor=imprint_seq(speed_norm(speed)), edgecolor="none")
    )

# Square canvas: the vector field has no preferred horizontal axis
fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)

sns.lineplot(
    data=shafts,
    x=EAST,
    y=NORTH,
    hue=SPEED,
    hue_norm=speed_norm,
    units="arrow",
    estimator=None,
    sort=False,
    palette=imprint_seq,
    linewidth=1.6,
    legend=False,
    ax=ax,
)
for head in head_patches:
    ax.add_patch(head)

# Colorbar for speed
sm = plt.cm.ScalarMappable(cmap=imprint_seq, norm=speed_norm)
sm.set_array([])
cbar = plt.colorbar(sm, ax=ax, shrink=0.8, pad=0.02)
cbar.set_label(SPEED, fontsize=10, color=INK)
cbar.ax.tick_params(labelsize=8, colors=INK_SOFT)
cbar.outline.set_edgecolor(INK_SOFT)

# Style
ax.set_xlabel(EAST, fontsize=10, color=INK)
ax.set_ylabel(NORTH, fontsize=10, color=INK)
ax.set_title("quiver-basic · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
ax.set_aspect("equal")
ax.grid(True, alpha=0.10, linewidth=0.8)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.spines["left"].set_color(INK_SOFT)
ax.spines["bottom"].set_color(INK_SOFT)
ax.set_xlim(np.nanmin(df[EAST]) - spacing, np.nanmax(df[EAST]) + spacing)
ax.set_ylim(np.nanmin(df[NORTH]) - spacing, np.nanmax(df[NORTH]) + spacing)

# Save
plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
