""" anyplot.ai
contour-filled: Filled Contour Plot
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 85/100 | Updated: 2027-01-02
"""

import os

import numpy as np
import pandas as pd
from contourpy import contour_generator
from plotnine import (
    aes,
    element_line,
    element_rect,
    element_text,
    geom_path,
    geom_raster,
    ggplot,
    guide_colorbar,
    labs,
    scale_fill_gradient2,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)
from scipy.interpolate import RectBivariateSpline


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint diverging ramp (red - page - blue)
DIV_LOW, DIV_MID, DIV_HIGH = "#AE3030", PAGE_BG, "#4467A3"

# Constants
LEVEL_MAX = 2.0  # levels run from -2 to 2 in steps of 0.4
N_LEVELS = 10  # number of evenly stepped bands
FINE_N = 400  # cells per side after refining the field

# Column constants
X = "X coordinate"  # role: x
Y = "Y coordinate"  # role: y
Z = "Field value"  # role: z

# Data: replace this block with your own grid, for example df = pd.read_csv("field.csv")
grid = np.linspace(-2 * np.pi, 2 * np.pi, 100)
gx, gy = np.meshgrid(grid, grid)
field = np.sin(gx) * np.cos(gy) + 0.5 * np.sin(2 * gx) * np.cos(gy) + 0.3 * np.cos(3 * gy) * np.sin(gx)
df = pd.DataFrame({X: gx.ravel(), Y: gy.ravel(), Z: field.ravel()})

# Plot
# Refine the field by cubic spline to a 400 x 400 grid, so band edges come out smooth
table = df.dropna(subset=[X, Y]).pivot(index=Y, columns=X, values=Z)
table = table.fillna(np.nanmean(table.to_numpy()))  # a missing cell takes the field mean
spline = RectBivariateSpline(table.index.to_numpy(), table.columns.to_numpy(), table.to_numpy(), kx=3, ky=3)
fine_x = np.linspace(table.columns.min(), table.columns.max(), FINE_N)
fine_y = np.linspace(table.index.min(), table.index.max(), FINE_N)
fine_gx, fine_gy = np.meshgrid(fine_x, fine_y)
fine = pd.DataFrame({X: fine_gx.ravel(), Y: fine_gy.ravel(), Z: spline(fine_y, fine_x).ravel()})

# Round levels, evenly stepped and symmetric around zero, the diverging midpoint
levels = np.linspace(-LEVEL_MAX, LEVEL_MAX, N_LEVELS + 1)
centers = (levels[:-1] + levels[1:]) / 2
band = np.clip(np.digitize(fine[Z], levels[1:-1]), 0, N_LEVELS - 1)
fine["Band"] = centers[band]

# Thin edge lines along every inner level, traced on the refined field
tracer = contour_generator(fine_x, fine_y, spline(fine_y, fine_x))
edges = pd.DataFrame(
    [
        {X: px, Y: py, "Edge": f"{level:.1f}-{i}"}
        for level in levels[1:-1]
        for i, line in enumerate(tracer.lines(level))
        for px, py in line
    ],
    columns=[X, Y, "Edge"],
)

plot = (
    ggplot(fine, aes(x=X, y=Y))
    + geom_raster(aes(fill="Band"), interpolate=False)
    + geom_path(aes(group="Edge"), data=edges, color=INK, size=0.25, alpha=0.55)
    + scale_fill_gradient2(
        low=DIV_LOW,
        mid=DIV_MID,
        high=DIV_HIGH,
        midpoint=0,
        limits=(-LEVEL_MAX, LEVEL_MAX),
        breaks=levels,
        labels=lambda b: [f"{v:.1f}" for v in b],
        name=Z,
        guide=guide_colorbar(nbin=N_LEVELS),
    )
    + scale_x_continuous(expand=(0, 0))
    + scale_y_continuous(expand=(0, 0))
    + labs(title="Interference field · contour-filled · python · plotnine · anyplot.ai")
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        panel_grid_major=element_line(color=INK, size=0.3, alpha=0.10),
        panel_grid_minor=element_line(color=INK, size=0.2, alpha=0.05),
        panel_border=element_rect(color=INK_SOFT, fill=None),
        axis_title=element_text(color=INK, size=10),
        axis_text=element_text(color=INK_SOFT, size=8),
        axis_line=element_line(color=INK_SOFT, size=0.5),
        plot_title=element_text(color=INK, size=12),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_text=element_text(color=INK_SOFT, size=8),
        legend_title=element_text(color=INK, size=9),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
