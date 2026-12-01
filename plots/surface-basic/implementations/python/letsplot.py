"""anyplot.ai
surface-basic: Basic 3D Surface Plot
Library: letsplot 4.10.1 | Python 3.13.13
Quality: pending | Updated: 2026-06-17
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
    ggplot,
    ggsize,
    labs,
    layer_tooltips,
    scale_fill_gradient2,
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

# Imprint diverging colormap: matte-red (negative) → neutral midpoint → blue (positive)
plot = (
    ggplot(poly_df, aes(x=POLY_X, y=POLY_Y, group=GROUP, fill=Z))
    + geom_polygon(color=INK_SOFT, size=0.15, alpha=1.0, tooltips=layer_tooltips().line(f"Z value: @{Z}{{.3f}}"))
    + scale_fill_gradient2(low="#AE3030", mid=DIV_MID, high="#4467A3", midpoint=0, name="Z Value")
    + labs(x="X (projected)", y="Z (height)", title="surface-basic · python · letsplot · anyplot.ai")
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        axis_title=element_text(size=12, color=INK),
        axis_text=element_text(size=10, color=INK_SOFT),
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
