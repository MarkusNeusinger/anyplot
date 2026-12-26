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
BOX = (1, 1, 0.8)
ax.set_box_aspect(BOX, zoom=1.12)
# Orthographic view: every sight line has the same direction, which keeps the hidden-curve test exact
ax.set_proj_type("ortho")
# Fixed draw order: surface first, then the level curves and the base-plane rings on top
ax.computed_zorder = False

# View from the trough's side: the trough in front, the peak behind it
AZIM, ELEV = -115, 30
ax.view_init(elev=ELEV, azim=AZIM)

# Base plane sits just below the lowest point of the relief
z_min = z_low - 0.8
ax.set_xlim(X.min(), X.max())
ax.set_ylim(Y.min(), Y.max())
ax.set_zlim(z_min, z_high)

# Surface: every face takes exactly the color the color bar gives for its height. Only the
# nearly flat plate (within 5 % of the range around zero) is see-through, the relief is opaque.
FLAT_BAND = 0.05 * (z_high - z_low)
face_z = (Z[:-1, :-1] + Z[1:, :-1] + Z[:-1, 1:] + Z[1:, 1:]) / 4
face_colors = np.zeros((*Z.shape, 4))
face_colors[:-1, :-1] = imprint_div(norm(face_z))
face_colors[:-1, :-1, 3] = np.where(np.abs(face_z) <= FLAT_BAND, 0.0, 1.0)
ax.plot_surface(
    X, Y, Z, facecolors=face_colors, shade=False, rstride=1, cstride=1, edgecolor="none", linewidth=0, antialiased=False
)

# 12 evenly spaced levels strictly inside the data range; on symmetric data the
# step skips zero, whose level curve would be the flat nodal lines of the plate
levels = np.linspace(z_low, z_high, 14)[1:-1]

# Sight direction toward the viewer in box units (the box is scaled by BOX, z measured from the base plane)
toward_viewer = np.array(
    [
        np.cos(np.radians(ELEV)) * np.cos(np.radians(AZIM)),
        np.cos(np.radians(ELEV)) * np.sin(np.radians(AZIM)),
        np.sin(np.radians(ELEV)),
    ]
)
x_span, y_span, z_span = X.max() - X.min(), Y.max() - Y.min(), z_high - z_min


def hidden_by_relief(px, py, pz):
    """True where an opaque part of the surface stands between the point and the viewer."""
    hidden = np.zeros(px.shape, dtype=bool)
    for t in np.arange(0.02, 2.5, 0.01):
        # walk toward the viewer in box units, then convert back to data units
        qx = px + t * toward_viewer[0] / BOX[0] * x_span
        qy = py + t * toward_viewer[1] / BOX[1] * y_span
        qz = pz + t * toward_viewer[2] / BOX[2] * z_span
        inside = (qx >= X.min()) & (qx <= X.max()) & (qy >= Y.min()) & (qy <= Y.max())
        fx = np.interp(qx, X[0], np.arange(X.shape[1]))
        fy = np.interp(qy, Y[:, 0], np.arange(Y.shape[0]))
        i0, j0 = np.minimum(fy.astype(int), Z.shape[0] - 2), np.minimum(fx.astype(int), Z.shape[1] - 2)
        wy, wx = fy - i0, fx - j0
        surface_z = (
            Z[i0, j0] * (1 - wy) * (1 - wx)
            + Z[i0 + 1, j0] * wy * (1 - wx)
            + Z[i0, j0 + 1] * (1 - wy) * wx
            + Z[i0 + 1, j0 + 1] * wy * wx
        )
        hidden |= inside & (surface_z > qz + 0.02) & (np.abs(surface_z) > FLAT_BAND)
    return hidden


# On-surface level curves — ink color, opaque, lifted to their heights; a curve breaks off
# where opaque relief covers it
flat_fig, flat_ax = plt.subplots()
flat_contours = flat_ax.contour(X, Y, Z, levels=levels)
plt.close(flat_fig)
for level, level_lines in zip(levels, flat_contours.allsegs, strict=True):
    for line in level_lines:
        # densify so the break sits where the relief edge crosses the curve
        t_line = np.arange(len(line))
        t_fine = np.linspace(0, len(line) - 1, (len(line) - 1) * 6 + 1)
        lx, ly = np.interp(t_fine, t_line, line[:, 0]), np.interp(t_fine, t_line, line[:, 1])
        visible = ~hidden_by_relief(lx, ly, np.full_like(lx, level))
        edges = np.flatnonzero(np.diff(np.concatenate(([0], visible.astype(int), [0]))))
        for start, stop in zip(edges[::2], edges[1::2], strict=True):
            if stop - start > 1:
                ax.plot(lx[start:stop], ly[start:stop], level, color=INK, linewidth=1.4, zorder=3)

# Projected contours onto the base plane — same levels, diverging marks ramp, kept in view
ax.contour(X, Y, Z, levels=levels, zdir="z", offset=z_min, cmap=imprint_div_marks, norm=norm, linewidths=1.4, zorder=2)

# Colorbar
cbar = fig.colorbar(ScalarMappable(norm=norm, cmap=imprint_div), ax=ax, pad=0.06, fraction=0.035, aspect=28)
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
    peak_z + 0.6,
    f"Peak: {peak_z:.1f} μm",
    fontsize=8,
    color=INK,
    bbox={"facecolor": ELEVATED_BG, "edgecolor": INK_SOFT, "alpha": 0.9, "boxstyle": "round,pad=0.3"},
    ha="center",
    zorder=4,
)

fig.subplots_adjust(left=0.15, right=0.90, top=0.95, bottom=0.04)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
