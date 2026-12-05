""" anyplot.ai
contour-3d: 3D Contour Plot
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 80/100 | Updated: 2026-12-05
"""

import os
import sys


# Remove script directory temporarily — local matplotlib.py would shadow the package
_here = sys.path.pop(0)

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import Normalize, TwoSlopeNorm, to_rgba


sys.path.insert(0, _here)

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
        "grid.alpha": 0.15,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Columns: set these to your table's column names
X_POS = "x Position (cm)"  # role: x
Y_POS = "y Position (cm)"  # role: y
DISPLACEMENT = "Displacement (μm)"  # role: z

# Data: replace this block with your own table, for example df = pd.read_csv("plate.csv")
# Vibration displacement on a plate (physical science context), one row per grid point
x = np.linspace(-5, 5, 40)
y = np.linspace(-5, 5, 40)
x_grid, y_grid = np.meshgrid(x, y)
z_raw = np.exp(-(x_grid**2 + y_grid**2) / 5) * np.cos(x_grid) * np.sin(y_grid)
df = pd.DataFrame({X_POS: x_grid.ravel(), Y_POS: y_grid.ravel(), DISPLACEMENT: z_raw.ravel() * 10})  # micrometers

# Plot: reads only df and the constants above
# Back to the grid: rows are y, columns are x, both in ascending numeric order
grid = df.pivot_table(index=Y_POS, columns=X_POS, values=DISPLACEMENT)
X, Y = np.meshgrid(grid.columns.to_numpy(), grid.index.to_numpy())
Z = grid.to_numpy()
z_low, z_high = np.nanmin(Z), np.nanmax(Z)

# Zero displacement (equilibrium) is a meaningful midpoint, so a diverging
# Imprint colormap maps naturally onto "above rest" vs "below rest" whenever
# the data cross it; data on one side of rest keep a plain linear scale.
imprint_div = sns.blend_palette(["#AE3030", PAGE_BG, "#4467A3"], as_cmap=True)
# Base-plane lines are marks on the page: a grey midpoint keeps near-zero rings visible
imprint_div_marks = sns.blend_palette(
    ["#AE3030", "#6B6A63" if THEME == "light" else "#686762", "#4467A3"], as_cmap=True
)
norm = TwoSlopeNorm(vmin=z_low, vcenter=0, vmax=z_high) if z_low < 0 < z_high else Normalize(vmin=z_low, vmax=z_high)

# Figure — square canvas suits a cube-shaped 3D box better than 16:9 (avoids
# the dead space a landscape figure leaves beside a centered 3D axes box)
fig = plt.figure(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax = fig.add_subplot(111, projection="3d")
ax.set_facecolor(PAGE_BG)
ax.set_box_aspect((1, 1, 0.8), zoom=0.98)
# mplot3d sorts whole artists by depth, which buries the level-curve collection
# behind the surface; a fixed draw order keeps the curves on top of the relief
ax.computed_zorder = False

# 3D surface
surf = ax.plot_surface(
    X, Y, Z, cmap=imprint_div, norm=norm, alpha=0.8, edgecolor="none", linewidth=0, antialiased=True, zorder=2
)

# 12 evenly spaced levels strictly inside the data range; on symmetric data the
# step skips zero, whose level curve would be the flat nodal lines of the plate
levels = np.linspace(z_low, z_high, 14)[1:-1]

# On-surface level curves — ink color, opaque, drawn after the surface
ax.contour(X, Y, Z, levels=levels, colors=INK, linestyles="solid", linewidths=1.4, zorder=3)

# Projected contours onto the base plane — same levels, diverging marks ramp
z_min = z_low - 0.8
ax.contour(X, Y, Z, levels=levels, zdir="z", offset=z_min, cmap=imprint_div_marks, norm=norm, linewidths=1.4, zorder=1)

# Colorbar
cbar = fig.colorbar(surf, ax=ax, pad=0.06, fraction=0.035, aspect=28)
cbar.set_label(DISPLACEMENT, fontsize=10, color=INK, labelpad=10)
cbar.ax.tick_params(labelsize=8, colors=INK_SOFT)
cbar.outline.set_edgecolor(INK_SOFT)

# Axis labels with physical units
ax.set_xlabel(X_POS, fontsize=10, color=INK, labelpad=8)
ax.set_ylabel(Y_POS, fontsize=10, color=INK, labelpad=8)
ax.set_zlabel(DISPLACEMENT, fontsize=10, color=INK, labelpad=8)
fig.suptitle("contour-3d · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK, y=0.97)

ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
ax.xaxis.label.set_color(INK)
ax.yaxis.label.set_color(INK)
ax.zaxis.label.set_color(INK)
ax.grid(True, alpha=0.15, color=INK_SOFT, linewidth=0.8)

ax.view_init(elev=25, azim=45)

# Panes — edges only, no fill
ax.xaxis.pane.fill = False
ax.yaxis.pane.fill = False
ax.zaxis.pane.fill = False
ax.xaxis.pane.set_edgecolor(INK_SOFT)
ax.yaxis.pane.set_edgecolor(INK_SOFT)
ax.zaxis.pane.set_edgecolor(INK_SOFT)
ax.xaxis.pane.set_alpha(0.1)
ax.yaxis.pane.set_alpha(0.1)
ax.zaxis.pane.set_alpha(0.1)

# mplot3d doesn't fully honor ax.grid(alpha=...) for pane grid lines —
# restyle the internal grid color/linewidth directly so the box reads as
# subtle theme chrome instead of bold high-contrast lines
subtle_grid = to_rgba(INK_SOFT, alpha=0.15)
for pane_axis in (ax.xaxis, ax.yaxis, ax.zaxis):
    pane_axis._axinfo["grid"].update(color=subtle_grid, linewidth=0.5)
    pane_axis.pane.set_linewidth(0.5)

# Peak annotation — identify and label the maximum displacement point
peak_idx = np.unravel_index(np.nanargmax(Z), Z.shape)
peak_x, peak_y, peak_z = X[peak_idx], Y[peak_idx], Z[peak_idx]
ax.text(
    peak_x,
    peak_y,
    peak_z + 0.6,
    f"Peak: {peak_z:.1f} μm",
    fontsize=8,
    color=INK,
    bbox={"facecolor": ELEVATED_BG, "edgecolor": INK_SOFT, "alpha": 0.9, "boxstyle": "round,pad=0.3"},
    ha="center",
    zorder=4,
)

fig.subplots_adjust(left=0.10, right=0.90, top=0.92, bottom=0.04)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
