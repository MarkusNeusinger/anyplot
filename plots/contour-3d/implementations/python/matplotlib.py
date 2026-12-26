"""anyplot.ai
contour-3d: 3D Contour Plot
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: pending | Updated: 2026-12-26
"""

import os

import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from scipy.interpolate import RegularGridInterpolator


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint continuous colormaps (sequential, single polarity): fields fill the surface, marks color the floor lines
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_FIELDS)
imprint_seq_marks = LinearSegmentedColormap.from_list("imprint_seq_marks", SEQ_MARKS)

# Constants
N_LEVELS = 12  # regular contour intervals

# Columns: set these to your table's column names
EAST = "Distance East (km)"  # role: x
NORTH = "Distance North (km)"  # role: y
ELEVATION = "Elevation (m)"  # role: z

# Data: replace this block with your own table, for example df = pd.read_csv("terrain.csv")
gx, gy = np.meshgrid(np.linspace(0, 10, 40), np.linspace(0, 10, 40))
df = pd.DataFrame(
    {
        EAST: gx.ravel(),
        NORTH: gy.ravel(),
        ELEVATION: (
            100 + 30 * np.sin(gx / 2) * np.cos(gy / 2) + 20 * np.exp(-((gx - 5) ** 2 + (gy - 5) ** 2) / 8)
        ).ravel(),
    }
)

# Plot
grid = df.pivot_table(index=NORTH, columns=EAST, values=ELEVATION)
X, Y = np.meshgrid(grid.columns.to_numpy(), grid.index.to_numpy())
Z = grid.to_numpy()
z_min, z_max = np.nanmin(Z), np.nanmax(Z)
levels = np.linspace(z_min, z_max, N_LEVELS + 2)[1:-1]
z_floor = z_min - 0.12 * (z_max - z_min)

VIEW_ELEV, VIEW_AZIM = 30, 45
BOX = np.array([4.0, 4.0, 3.0])  # x : y : z extent of the 3D box
LINE_COLOR = "#FFFFFF" if THEME == "light" else INK  # level curves on the surface, 3:1 against its colors

fig = plt.figure(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax = fig.add_subplot(111, projection="3d", facecolor=PAGE_BG, proj_type="ortho", computed_zorder=False)
ax.set_box_aspect(BOX)
for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
    axis.pane.set_facecolor(PAGE_BG)
    axis.pane.set_edgecolor(INK_SOFT)
    axis.pane.set_alpha(0.1)
    axis.line.set_color(INK_SOFT)
    axis._axinfo["grid"].update(
        color=(*mcolors.to_rgb(INK_SOFT), 0.3), linewidth=0.3
    )  # fainter than the base-plane contours
    axis._axinfo["axisline"].update(color=INK_SOFT)

# Opaque terrain surface, colored by elevation
surf = ax.plot_surface(X, Y, Z, cmap=imprint_seq, alpha=1, edgecolor="none", antialiased=True, zorder=1)
ax.set_zlim(z_floor, z_max)

# Direction from the scene towards the camera, in data units, for the hidden-line test
elev, azim = np.radians(VIEW_ELEV), np.radians(VIEW_AZIM)
span = np.array([np.ptp(X), np.ptp(Y), z_max - z_floor])
to_camera = np.array([np.cos(elev) * np.cos(azim), np.cos(elev) * np.sin(azim), np.sin(elev)]) * span / BOX
to_camera /= np.linalg.norm(to_camera) / np.linalg.norm(span) * 0.01


surface_height = RegularGridInterpolator((Y[:, 0], X[0]), Z, method="linear", bounds_error=False, fill_value=None)


def is_visible(points):
    """True where no part of the surface lies between a point and the camera."""
    visible = np.ones(len(points), dtype=bool)
    for step in range(1, 400):
        ray = points + step * to_camera
        inside = (ray[:, 0] >= X[0, 0]) & (ray[:, 0] <= X[0, -1]) & (ray[:, 1] >= Y[0, 0]) & (ray[:, 1] <= Y[-1, 0])
        if not inside.any():
            break
        visible &= ~(inside & (surface_height(ray[:, [1, 0]]) > ray[:, 2] + 0.15))
    return visible


outline_fig, outline_ax = plt.subplots()  # a flat axes only to trace the level curves
segments = outline_ax.contour(X, Y, Z, levels=levels).allsegs
plt.close(outline_fig)
for level, lines in zip(levels, segments, strict=True):
    # Level curves on the surface, and the same levels projected onto the base plane,
    # each cut where a nearer slope covers it
    for height, style in (
        (level + 0.15, {"color": LINE_COLOR, "linewidth": 0.9, "zorder": 2, "solid_capstyle": "round"}),
        (z_floor, {"color": imprint_seq_marks((level - z_min) / (z_max - z_min)), "linewidth": 0.8, "zorder": 0}),
    ):
        for xy in lines:
            dense = np.vstack(
                [np.linspace(a, b, 8, endpoint=False) for a, b in zip(xy[:-1], xy[1:], strict=True)] + [xy[-1:]]
            )
            points = np.column_stack([dense, np.full(len(dense), height)])
            for run in np.split(np.arange(len(points)), np.flatnonzero(np.diff(is_visible(points)) != 0) + 1):
                if len(run) > 1 and is_visible(points[run[:1]])[0]:
                    ax.plot(*points[run].T, **style)

# Chrome
ax.set_xlabel(EAST, fontsize=10, color=INK, labelpad=6)
ax.set_ylabel(NORTH, fontsize=10, color=INK, labelpad=6)
ax.set_zlabel(ELEVATION, fontsize=10, color=INK, labelpad=4)
ax.set_title("contour-3d · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=2)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
ax.tick_params(axis="z", labelsize=8, colors=INK_SOFT)
ax.view_init(elev=VIEW_ELEV, azim=VIEW_AZIM)

cbar = fig.colorbar(surf, ax=ax, shrink=0.6, aspect=15, pad=0.08)
cbar.set_label(ELEVATION, fontsize=10, color=INK)
cbar.ax.tick_params(labelsize=8, colors=INK_SOFT)
cbar.outline.set_edgecolor(INK_SOFT)

fig.subplots_adjust(left=0.02, right=0.95, top=0.95, bottom=0.03)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
