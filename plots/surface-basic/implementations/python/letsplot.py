"""anyplot.ai
surface-basic: Basic 3D Surface Plot
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_rect,
    element_text,
    geom_polygon,
    geom_segment,
    geom_text,
    ggplot,
    ggsize,
    labs,
    layer_tooltips,
    scale_fill_gradient2,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)
from lets_plot.export import ggsave


LetsPlot.setup_html()

# Theme-adaptive chrome tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint diverging midpoint is theme-adaptive
DIV_MID = "#FAF8F1" if THEME == "light" else "#1A1A17"

# Constants
ELEVATION = 25  # view elevation in degrees
AZIMUTH = 45  # view azimuth in degrees

# Columns: set these to your table's column names
X = "x"  # role: x
Y = "y"  # role: y
Z = "z"  # role: z

# Data: replace this block with your own grid, for example df = pd.read_csv("surface.csv") with one row per (x, y) point
n_points = 40
axis_values = np.linspace(-3, 3, n_points)
grid_x, grid_y = np.meshgrid(axis_values, axis_values)
df = pd.DataFrame({X: grid_x.ravel(), Y: grid_y.ravel(), Z: (np.sin(grid_x) * np.cos(grid_y)).ravel()})

# Plot: reads only df and the constants above
surface = df.pivot(index=Y, columns=X, values=Z)
x = surface.columns.to_numpy()
y = surface.index.to_numpy()
X_grid, Y_grid = np.meshgrid(x, y)
Z_grid = surface.to_numpy()
n_y, n_x = Z_grid.shape

# 3D → 2D projection
elev_rad = np.radians(ELEVATION)
azim_rad = np.radians(AZIMUTH)
X_rot = X_grid * np.cos(azim_rad) - Y_grid * np.sin(azim_rad)
Y_rot = X_grid * np.sin(azim_rad) + Y_grid * np.cos(azim_rad)
X_proj = X_rot
Z_proj = Y_rot * np.sin(elev_rad) + Z_grid * np.cos(elev_rad)

# Build quads with painter's algorithm (back-to-front depth sort)
quads = []
for i in range(n_y - 1):
    for j in range(n_x - 1):
        corners_x = [X_proj[i, j], X_proj[i, j + 1], X_proj[i + 1, j + 1], X_proj[i + 1, j]]
        corners_y = [Z_proj[i, j], Z_proj[i, j + 1], Z_proj[i + 1, j + 1], Z_proj[i + 1, j]]
        avg_z = (Z_grid[i, j] + Z_grid[i, j + 1] + Z_grid[i + 1, j + 1] + Z_grid[i + 1, j]) / 4
        depth = (Y_rot[i, j] + Y_rot[i, j + 1] + Y_rot[i + 1, j + 1] + Y_rot[i + 1, j]) / 4
        quads.append((depth, corners_x, corners_y, avg_z))

quads.sort(key=lambda q: q[0], reverse=True)

POLY_X, POLY_Y, GROUP = "x_projected", "z_projected", "quad"
poly_data = []
for group_id, (_, corners_x, corners_y, avg_z) in enumerate(quads):
    for cx, cy in zip(corners_x, corners_y, strict=True):
        poly_data.append({POLY_X: cx, POLY_Y: cy, Z: avg_z, GROUP: group_id})

poly_df = pd.DataFrame(poly_data)


# Column names of the axis-drawing frames
SEG_X0, SEG_Y0, SEG_X1, SEG_Y1 = "seg_x0", "seg_y0", "seg_x1", "seg_y1"
AX_X, AX_Y, AX_LABEL = "ax_x", "ax_y", "ax_label"


# 3D box axes drawn in the same projection: x along the front-right floor edge,
# y along the front-left floor edge, z up the left corner
def project(px, py, pz):
    """Screen coordinates of a data point under the surface's view."""
    return (
        px * np.cos(azim_rad) - py * np.sin(azim_rad),
        (px * np.sin(azim_rad) + py * np.cos(azim_rad)) * np.sin(elev_rad) + pz * np.cos(elev_rad),
    )


z_floor = np.floor(Z_grid.min())
z_top = np.ceil(Z_grid.max())
x_ticks = np.linspace(x.min(), x.max(), 5)
y_ticks = np.linspace(y.min(), y.max(), 5)
z_ticks = np.linspace(z_floor, z_top, 5)
span = X_proj.max() - X_proj.min()
pad = 0.035 * span

edges = [  # axis lines: start, end
    (project(x.min(), y.min(), z_floor), project(x.max(), y.min(), z_floor)),
    (project(x.min(), y.min(), z_floor), project(x.min(), y.max(), z_floor)),
    (project(x.min(), y.max(), z_floor), project(x.min(), y.max(), z_top)),
]
axis_df = pd.DataFrame(
    {
        SEG_X0: [e[0][0] for e in edges],
        SEG_Y0: [e[0][1] for e in edges],
        SEG_X1: [e[1][0] for e in edges],
        SEG_Y1: [e[1][1] for e in edges],
    }
)

tick_rows = []
for v in x_ticks:
    px, py = project(v, y.min(), z_floor)
    tick_rows.append((px + 1.4 * pad, py - 0.9 * pad, f"{v:g}"))
for v in y_ticks:
    px, py = project(x.min(), v, z_floor)
    tick_rows.append((px - 1.4 * pad, py - 0.9 * pad, f"{v:g}"))
for v in z_ticks:
    px, py = project(x.min(), y.max(), v)
    tick_rows.append((px - 1.6 * pad, py, f"{v:g}"))
tick_df = pd.DataFrame(tick_rows, columns=[AX_X, AX_Y, AX_LABEL])

title_rows = []
px, py = project((x.min() + x.max()) / 2, y.min(), z_floor)
title_rows.append((px + 1.8 * pad, py - 3.2 * pad, "X"))
px, py = project(x.min(), (y.min() + y.max()) / 2, z_floor)
title_rows.append((px - 1.8 * pad, py - 3.2 * pad, "Y"))
px, py = project(x.min(), y.max(), (z_floor + z_top) / 2)
title_rows.append((px - 3.6 * pad, py, "Z"))
axis_title_df = pd.DataFrame(title_rows, columns=[AX_X, AX_Y, AX_LABEL])

x_lim = [tick_df[AX_X].min() - 4 * pad, X_proj.max() + 3 * pad]
y_lim = [tick_df[AX_Y].min() - 4 * pad, Z_proj.max() + 2 * pad]

# Imprint diverging colormap: matte-red (negative) → neutral midpoint → blue (positive)
plot = (
    ggplot(poly_df, aes(x=POLY_X, y=POLY_Y, group=GROUP, fill=Z))
    + geom_polygon(color=INK_SOFT, size=0.15, alpha=1.0, tooltips=layer_tooltips().line(f"Z value: @{Z}{{.3f}}"))
    + geom_segment(
        aes(x=SEG_X0, y=SEG_Y0, xend=SEG_X1, yend=SEG_Y1), data=axis_df, color=INK_SOFT, size=0.6, inherit_aes=False
    )
    + geom_text(aes(x=AX_X, y=AX_Y, label=AX_LABEL), data=tick_df, color=INK_SOFT, size=4, inherit_aes=False)
    + geom_text(
        aes(x=AX_X, y=AX_Y, label=AX_LABEL), data=axis_title_df, color=INK, size=5, fontface="bold", inherit_aes=False
    )
    + scale_x_continuous(limits=x_lim)
    + scale_y_continuous(limits=y_lim)
    + scale_fill_gradient2(low="#AE3030", mid=DIV_MID, high="#4467A3", midpoint=0, name="Z Value")
    + labs(title="surface-basic · python · letsplot · anyplot.ai")
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        axis_title=element_blank(),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        plot_title=element_text(size=16, color=INK),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_title=element_text(size=12, color=INK),
        panel_grid=element_blank(),
        axis_line=element_blank(),
    )
    + ggsize(800, 450)
)

# scale=4 → 3200×1800 px (landscape, per canvas contract)
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
