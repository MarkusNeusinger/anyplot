"""anyplot.ai
quiver-basic: Basic Quiver Plot
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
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
HEAD_PX = 22  # head length in canvas pixels; never longer than the arrow itself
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

# Square canvas: the vector field has no preferred horizontal axis
fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)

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
plt.tight_layout()
fig.canvas.draw()

# Pixels per data unit on the final canvas, to size heads in pixels
px_per_unit = np.subtract(*ax.transData.transform([(1, 0), (0, 0)])[:, 0])

# Heads: filled triangles at each tip, at most as long as their arrow, colored like their shaft
length = arrow_scale * df[SPEED]
head_length = np.minimum(HEAD_PX / px_per_unit, length)
angle = np.arctan2(df[V_NORTH], df[U_EAST])
tip_x = df[EAST] + length * np.cos(angle)
tip_y = df[NORTH] + length * np.sin(angle)
base_x = tip_x - head_length * np.cos(angle)
base_y = tip_y - head_length * np.sin(angle)

# Shafts: two rows per arrow (tail, head base) for sns.lineplot, one hue-mapped line per arrow
tails = df[[EAST, NORTH, SPEED]].assign(arrow=df.index, order=0)
bases = tails.assign(order=1)
bases[EAST] = base_x
bases[NORTH] = base_y
shafts = pd.concat([tails, bases], ignore_index=True).sort_values(["arrow", "order"])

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
    linewidth=1.2,
    solid_capstyle="butt",
    legend=False,
    ax=ax,
)

half_width = head_length * np.tan(HEAD_HALF_ANGLE)
for i in df.index:
    left = (base_x[i] - half_width[i] * np.sin(angle[i]), base_y[i] + half_width[i] * np.cos(angle[i]))
    right = (base_x[i] + half_width[i] * np.sin(angle[i]), base_y[i] - half_width[i] * np.cos(angle[i]))
    ax.add_patch(
        Polygon(
            [(tip_x[i], tip_y[i]), left, right],
            closed=True,
            facecolor=imprint_seq(speed_norm(df[SPEED][i])),
            edgecolor="none",
        )
    )

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
