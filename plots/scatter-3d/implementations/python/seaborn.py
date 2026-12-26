"""anyplot.ai
scatter-3d: 3D Scatter Plot
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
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

# Imprint palette, continuous ramp for marks (colored points on the page)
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
    },
)

# Constants
SEED = 42
STRETCH = 10  # depth is drawn this many times longer than east and north
EAST = "East (m)"  # role: x
NORTH = "North (m)"  # role: y
DEPTH = "Depth (m), stretched 10 times"  # role: z
MOISTURE = "Moisture (%)"  # role: color

# Data
rng = np.random.default_rng(SEED)
holes = pd.DataFrame([(e, n) for e in (15, 45, 75, 105) for n in (13, 40, 67)], columns=[EAST, NORTH])
depths = np.arange(0.5, 6.01, 0.5)
df = holes.loc[holes.index.repeat(len(depths))].reset_index(drop=True)
df[DEPTH] = np.tile(depths, len(holes))
# A wet layer dips from about 1.5 m in the south-west to about 5 m in the north-east
tilt = (df[EAST] / (df[EAST].max() + df[EAST].min()) + df[NORTH] / (df[NORTH].max() + df[NORTH].min())) / 2
layer_depth = 1.5 + 3.5 * tilt
wetness = np.exp(-(((df[DEPTH] - layer_depth) / 0.9) ** 2)) + rng.normal(0, 0.04, len(df))
df[MOISTURE] = 9 + 33 * (wetness - wetness.min()) / (wetness.max() - wetness.min())

# Plot
fig = plt.figure(figsize=(8, 4.5), dpi=400)
ax = fig.add_axes((-0.02, 0.03, 0.86, 0.94), projection="3d")
cax = fig.add_axes((0.915, 0.18, 0.014, 0.6))

x_hi = df[EAST].max() + df[EAST].min()
y_hi = df[NORTH].max() + df[NORTH].min()
z_hi = df[DEPTH].max()
ax.set_xlim(0, x_hi)
ax.set_ylim(0, y_hi)
ax.set_zlim(z_hi, 0)
ax.set_box_aspect((x_hi, y_hi, z_hi * STRETCH), zoom=1.2)
ax.view_init(elev=24, azim=-58)

# Thin drop lines from each sample to the floor (the deepest plane)
gap = np.full(len(df), np.nan)
ax.plot(
    np.column_stack([df[EAST], df[EAST], gap]).ravel(),
    np.column_stack([df[NORTH], df[NORTH], gap]).ravel(),
    np.column_stack([df[DEPTH], np.full(len(df), z_hi), gap]).ravel(),
    color=INK_SOFT,
    linewidth=0.4,
    alpha=0.45,
    zorder=1,
)

points = ax.scatter(
    df[EAST],
    df[NORTH],
    df[DEPTH],
    c=df[MOISTURE],
    cmap=imprint_seq,
    vmin=df[MOISTURE].min(),
    vmax=df[MOISTURE].max(),
    s=70,
    alpha=1.0,
    edgecolors=PAGE_BG,
    linewidth=0.4,
    depthshade=False,
    zorder=5,
)

ax.set_xlabel(EAST, fontsize=11, labelpad=4)
ax.set_ylabel(NORTH, fontsize=11, labelpad=4)
ax.set_zlabel(DEPTH, fontsize=11, labelpad=2)
ax.set_title(
    "Soil Moisture in a Field · scatter-3d · python · seaborn · anyplot.ai", fontsize=14, fontweight="medium", y=0.95
)
ax.tick_params(axis="both", labelsize=9, pad=0)
ax.tick_params(axis="z", pad=2)
ax.zaxis.set_major_locator(MaxNLocator(nbins=7, steps=[1, 2, 5, 10]))

for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
    axis.pane.set_facecolor(PAGE_BG)
    axis.pane.set_edgecolor(INK_SOFT)
    axis._axinfo["grid"].update(color=INK_SOFT, linewidth=0.4, alpha=0.3)

cbar = fig.colorbar(points, cax=cax, ticks=MaxNLocator(nbins=5, steps=[1, 2, 5, 10]))
cbar.set_label(MOISTURE, fontsize=11, color=INK)
cbar.ax.tick_params(labelsize=9, colors=INK_SOFT)
cbar.outline.set_edgecolor(INK_SOFT)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
