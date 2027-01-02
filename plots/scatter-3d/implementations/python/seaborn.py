""" anyplot.ai
scatter-3d: 3D Scatter Plot
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 82/100 | Updated: 2027-01-02
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import MaxNLocator


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "#1A1A17" if THEME == "light" else "#F0EFE8"

# Imprint continuous ramp for marks (style guide, "Continuous Data")
RAMP_STOPS = (
    [(0, "#009E73"), (0.687, "#024582"), (1, "#351E45")]
    if THEME == "light"
    else [(0, "#6F7E20"), (0.21, "#009E73"), (1, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", RAMP_STOPS)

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
    },
)

# Constants
SEED = 42
FIELD_EAST_M = 120.0
FIELD_NORTH_M = 80.0
DEPTH_STEP_M = 0.5
DEPTH_MAX_M = 6.0
DEPTH_STRETCH = 10
MOISTURE_MIN, MOISTURE_MAX = 9, 42
EAST = "East (m)"  # role: x
NORTH = "North (m)"  # role: y
DEPTH = "Depth (m), stretched 10 times"  # role: z
MOISTURE = "Moisture (%)"  # role: color

# Data
rng = np.random.default_rng(SEED)
bore_east = np.array([15, 45, 75, 105] * 3, dtype=float) + rng.uniform(-6, 6, 12)
bore_north = np.repeat([14, 40, 66], 4).astype(float) + rng.uniform(-5, 5, 12)
depths = np.arange(DEPTH_STEP_M, DEPTH_MAX_M + DEPTH_STEP_M / 2, DEPTH_STEP_M)
df = pd.DataFrame(
    {
        EAST: np.repeat(bore_east, len(depths)),
        NORTH: np.repeat(bore_north, len(depths)),
        DEPTH: np.tile(depths, len(bore_east)),
    }
)
# A wet layer dips from about 1.5 m in the south-west to about 5 m in the north-east
along_dip = (df[EAST] / FIELD_EAST_M + df[NORTH] / FIELD_NORTH_M) / 2
layer_depth = 1.5 + 3.5 * (along_dip - along_dip.min()) / (along_dip.max() - along_dip.min())
wet = np.exp(-(((df[DEPTH] - layer_depth) / 0.9) ** 2))
moisture = 12 + 26 * wet + rng.normal(0, 1.2, len(df))
df[MOISTURE] = np.clip(moisture, MOISTURE_MIN, MOISTURE_MAX).round(1)

# Plot
fig = plt.figure(figsize=(8, 4.5), dpi=400)
ax = fig.add_axes([0.0, 0.03, 0.86, 0.86], projection="3d")
ax.set_box_aspect((FIELD_EAST_M, FIELD_NORTH_M, DEPTH_MAX_M * DEPTH_STRETCH), zoom=1.14)

# Drop lines: one thin segment per sample, from the point down to the floor
floor = df[DEPTH].max() + DEPTH_STEP_M
sep = np.full(len(df), np.nan)
drop_x = np.column_stack([df[EAST], df[EAST], sep]).ravel()
drop_y = np.column_stack([df[NORTH], df[NORTH], sep]).ravel()
drop_z = np.column_stack([df[DEPTH], np.full(len(df), floor), sep]).ravel()
ax.plot(drop_x, drop_y, drop_z, color=INK_SOFT, linewidth=0.35, alpha=0.4, zorder=1)

points = ax.scatter(
    df[EAST],
    df[NORTH],
    df[DEPTH],
    c=df[MOISTURE],
    cmap=imprint_seq,
    vmin=MOISTURE_MIN,
    vmax=MOISTURE_MAX,
    s=34,
    alpha=1.0,
    edgecolors=PAGE_BG,
    linewidth=0.3,
    depthshade=False,
    zorder=5,
)

ax.set_xlim(0, FIELD_EAST_M)
ax.set_ylim(0, FIELD_NORTH_M)
ax.xaxis.set_major_locator(MaxNLocator(nbins=5, steps=[1, 2, 3, 5, 10]))
ax.yaxis.set_major_locator(MaxNLocator(nbins=5, steps=[1, 2, 5, 10]))
ax.set_zlim(floor, 0)
ax.zaxis.set_major_locator(MaxNLocator(nbins=5, steps=[1, 2, 5, 10]))
ax.set_xlabel(EAST, fontsize=10, labelpad=8)
ax.set_ylabel(NORTH, fontsize=10, labelpad=8)
ax.set_zlabel(DEPTH, fontsize=10, labelpad=6)
ax.tick_params(axis="both", labelsize=8, pad=0)
ax.tick_params(axis="z", labelsize=8, pad=2)

for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
    axis.pane.set_facecolor(PAGE_BG)
    axis.pane.set_edgecolor(INK_SOFT)
    axis._axinfo["grid"].update(color=GRID, linewidth=0.4, alpha=0.12)

ax.view_init(elev=22, azim=-55)

cax = fig.add_axes([0.885, 0.2, 0.014, 0.5])
cbar = fig.colorbar(points, cax=cax)
cbar.set_label(MOISTURE, fontsize=10, color=INK)
cbar.ax.tick_params(labelsize=8, color=INK_SOFT, labelcolor=INK_SOFT)
cbar.outline.set_edgecolor(INK_SOFT)

fig.text(
    0.5,
    0.965,
    "Soil Moisture in a Field · scatter-3d · python · seaborn · anyplot.ai",
    ha="center",
    va="top",
    fontsize=12,
    fontweight="medium",
    color=INK,
)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
