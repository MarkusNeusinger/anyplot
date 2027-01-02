"""anyplot.ai
contour-3d: 3D Contour Plot
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-05
"""

import os
import sys


# Remove script directory temporarily — local matplotlib.py would shadow the package
_here = sys.path.pop(0)

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.cm import ScalarMappable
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
grid_x, grid_y = grid.columns.to_numpy(), grid.index.to_numpy()
X, Y = np.meshgrid(grid_x, grid_y)
Z = grid.to_numpy()
z_low, z_high = np.nanmin(Z), np.nanmax(Z)
z_span = z_high - z_low

# Zero displacement (equilibrium) is a meaningful midpoint, so a diverging
# Imprint colormap maps naturally onto "above rest" vs "below rest" whenever
# the data cross it; data on one side of rest keep a plain linear scale.
imprint_div = sns.blend_palette(["#AE3030", PAGE_BG, "#4467A3"], as_cmap=True)
# Base-plane lines are marks on the page: a grey midpoint keeps near-zero rings visible
imprint_div_marks = sns.blend_palette(
    ["#AE3030", "#6B6A63" if THEME == "light" else "#686762", "#4467A3"], as_cmap=True
)
norm = TwoSlopeNorm(vmin=z_low, vcenter=0, vmax=z_high) if z_low < 0 < z_high else Normalize(vmin=z_low, vmax=z_high)

# Only the nearly flat plate (within 5 % of the range around rest) is see-through
flat_band = 0.05 * z_span

# Figure — square canvas suits a cube-shaped 3D box better than 16:9 (avoids
# the dead space a landscape figure leaves beside a centered 3D axes box)
fig = plt.figure(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax = fig.add_subplot(111, projection="3d")
ax.set_facecolor(PAGE_BG)
BOX = (1, 1, 0.8)
ax.set_box_aspect(BOX, zoom=1.0)
# Orthographic view keeps the sight lines parallel, so what an opaque wall hides is exact
ax.set_proj_type("ortho")
# mplot3d sorts whole artists by depth; a fixed draw order puts the level curves on top of
# the relief, and the occlusion test below cuts them where an opaque wall stands in front
ax.computed_zorder = False

# Limits are fixed so the sight lines can be computed in data units
z_base = z_low - 0.06 * z_span
z_top = z_high + 0.06 * z_span
ax.set_xlim(grid_x[0], grid_x[-1])
ax.set_ylim(grid_y[0], grid_y[-1])
ax.set_zlim(z_base, z_top)
ELEV, AZIM = 30, -115
ax.view_init(elev=ELEV, azim=AZIM)

# 3D surface: each cell takes exactly the color bar's color for its height, unlit and opaque;
# only the cells inside the flat band are transparent
z_cell = (Z[:-1, :-1] + Z[1:, :-1] + Z[:-1, 1:] + Z[1:, 1:]) / 4
cell_rgba = imprint_div(norm(z_cell))
cell_rgba[..., 3] = np.where(np.abs(z_cell) > flat_band, 1.0, 0.0)
ax.plot_surface(
    X, Y, Z, facecolors=cell_rgba, shade=False, rstride=1, cstride=1, edgecolor="none", linewidth=0, zorder=2
)
color_source = ScalarMappable(norm=norm, cmap=imprint_div)


def sight_hidden(points):
    """Mark each (x, y, z) point that an opaque part of the surface covers from the viewer."""
    toward_viewer = np.array(
        [
            np.cos(np.radians(ELEV)) * np.cos(np.radians(AZIM)),
            np.cos(np.radians(ELEV)) * np.sin(np.radians(AZIM)),
            np.sin(np.radians(ELEV)),
        ]
    )
    # Box units back to data units along each axis
    spans = np.array([np.ptp(grid_x), np.ptp(grid_y), z_top - z_base])
    direction = toward_viewer * spans / np.array(BOX)
    start = points[:, None, :]
    length = (z_top - points[:, 2]) / direction[2]
    steps = 0.01 + (length[:, None] - 0.01) * np.linspace(0, 1, 240)[None, :]
    ray = start + steps[..., None] * direction
    inside = (
        (ray[..., 0] >= grid_x[0])
        & (ray[..., 0] <= grid_x[-1])
        & (ray[..., 1] >= grid_y[0])
        & (ray[..., 1] <= grid_y[-1])
    )
    col = np.clip(np.searchsorted(grid_x, ray[..., 0]) - 1, 0, len(grid_x) - 2)
    row = np.clip(np.searchsorted(grid_y, ray[..., 1]) - 1, 0, len(grid_y) - 2)
    tx = (ray[..., 0] - grid_x[col]) / (grid_x[col + 1] - grid_x[col])
    ty = (ray[..., 1] - grid_y[row]) / (grid_y[row + 1] - grid_y[row])
    height = (
        Z[row, col] * (1 - tx) * (1 - ty)
        + Z[row, col + 1] * tx * (1 - ty)
        + Z[row + 1, col] * (1 - tx) * ty
        + Z[row + 1, col + 1] * tx * ty
    )
    covers = inside & (np.abs(height) > flat_band) & (height > ray[..., 2] + 0.01 * z_span)
    return covers.any(axis=1)


def draw_visible(path, level, z_plane, **style):
    """Draw a level curve at height z_plane, broken off wherever an opaque wall covers it."""
    # Denser vertices so the break falls where the wall's edge is
    along = np.arange(len(path))
    fine = np.linspace(0, len(path) - 1, 4 * len(path))
    points = np.column_stack([np.interp(fine, along, path[:, 0]), np.interp(fine, along, path[:, 1])])
    points = np.column_stack([points, np.full(len(points), z_plane)])
    shown = ~sight_hidden(points)
    edges = np.flatnonzero(np.diff(np.concatenate([[0], shown.astype(int), [0]])))
    for begin, end in zip(edges[::2], edges[1::2], strict=True):
        if end - begin > 1:
            ax.plot(*points[begin:end].T, **style)


# 12 evenly spaced levels strictly inside the data range; on symmetric data the
# step skips zero, whose level curve would be the flat nodal lines of the plate
levels = np.linspace(z_low, z_high, 14)[1:-1]
# Level paths come from a throwaway flat contour; only the visible runs are drawn below
flat_fig, flat_ax = plt.subplots()
level_paths = flat_ax.contour(X, Y, Z, levels=levels).allsegs
plt.close(flat_fig)
for level, paths in zip(levels, level_paths, strict=True):
    for path in paths:
        # On-surface level curves — ink color, opaque, at their own height
        draw_visible(path, level, level, color=INK, linewidth=1.4, solid_capstyle="round", zorder=3)
        # Projected contours on the base plane — same levels, diverging marks ramp
        draw_visible(
            path, level, z_base, color=imprint_div_marks(norm(level)), linewidth=1.4, solid_capstyle="round", zorder=3
        )

# Colorbar
cbar = fig.colorbar(color_source, ax=ax, pad=0.06, fraction=0.035, aspect=28)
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
    peak_z + 0.05 * z_span,
    f"Peak: {peak_z:.1f} μm",
    fontsize=8,
    color=INK,
    bbox={"facecolor": ELEVATED_BG, "edgecolor": INK_SOFT, "alpha": 0.9, "boxstyle": "round,pad=0.3"},
    ha="center",
    zorder=4,
)

fig.subplots_adjust(left=0.10, right=0.90, top=0.92, bottom=0.04)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
