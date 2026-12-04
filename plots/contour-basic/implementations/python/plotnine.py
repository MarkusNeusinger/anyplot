""" anyplot.ai
contour-basic: Basic Contour Plot
Library: plotnine 0.15.9 | Python 3.14.10
Quality: 83/100 | Created: 2026-12-04
"""

import os
import sys


# Prevent this file from shadowing the installed plotnine package
_here = os.path.dirname(os.path.abspath(__file__))
if _here in sys.path:
    sys.path.remove(_here)
if "" in sys.path:
    sys.path.remove("")

import contourpy
import numpy as np
import pandas as pd
from plotnine import (
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_path,
    geom_raster,
    ggplot,
    labs,
    scale_fill_gradientn,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp for fields (colored cells fill the plot), stops per theme
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
N_LEVELS = 12  # number of evenly stepped isolines

# Columns: set these to your table's column names
LON = "Longitude (°E)"  # role: x
LAT = "Latitude (°N)"  # role: y
PRESSURE = "Pressure (hPa)"  # role: z

# Data: replace this block with your own table, for example df = pd.read_csv("field.csv")
# Atmospheric pressure field: two-cell anticyclone system over a regional domain
lon = np.linspace(-10, 10, 150)
lat = np.linspace(-8, 8, 150)
grid_lon, grid_lat = np.meshgrid(lon, lat)
pressure = (
    1013.0
    + 12.0 * np.exp(-((grid_lon - 3) ** 2 + (grid_lat - 2) ** 2) / 8)
    + 7.0 * np.exp(-((grid_lon + 5) ** 2 + (grid_lat + 3) ** 2) / 10)
    - 5.0 * np.exp(-((grid_lon - 1) ** 2 + (grid_lat + 5) ** 2) / 4)
)
df = pd.DataFrame({LON: grid_lon.ravel(), LAT: grid_lat.ravel(), PRESSURE: pressure.ravel()})

# Plot: reads only df and the constants above
grid = df.pivot_table(index=LAT, columns=LON, values=PRESSURE)
levels = np.linspace(df[PRESSURE].min(), df[PRESSURE].max(), N_LEVELS)

# Extract isoline paths via contourpy (plotnine 0.15 lacks geom_contour)
generator = contourpy.contour_generator(x=grid.columns.to_numpy(), y=grid.index.to_numpy(), z=grid.to_numpy())
paths = [path for level in levels for path in generator.lines(level) if len(path) >= 2]
line_df = pd.concat(
    [pd.DataFrame({"x": path[:, 0], "y": path[:, 1], "group": gid}) for gid, path in enumerate(paths)],
    ignore_index=True,
)

anyplot_theme = theme(
    figure_size=(8, 4.5),
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_border=element_blank(),
    axis_line=element_blank(),
    panel_grid_major=element_line(color=INK, size=0.3, alpha=0.1),
    panel_grid_minor=element_line(color=INK, size=0.2, alpha=0.05),
    axis_title=element_text(color=INK, size=10),
    axis_text=element_text(color=INK_SOFT, size=8),
    plot_title=element_text(color=INK, size=12),
    legend_background=element_rect(fill=ELEVATED_BG, color="none"),
    legend_key=element_rect(fill=ELEVATED_BG, color="none"),
    legend_text=element_text(color=INK_SOFT, size=8),
    legend_title=element_text(color=INK, size=10),
)

plot = (
    ggplot()
    + geom_raster(df, aes(x=LON, y=LAT, fill=PRESSURE), interpolate=True)
    + geom_path(line_df, aes(x="x", y="y", group="group"), color=PAGE_BG, size=0.5, alpha=0.7)
    + scale_fill_gradientn(colors=[c for _, c in SEQ_FIELDS], values=[p for p, _ in SEQ_FIELDS], name="Pressure\n(hPa)")
    + scale_x_continuous(expand=(0, 0))
    + scale_y_continuous(expand=(0, 0))
    + labs(x=LON, y=LAT, title="contour-basic · python · plotnine · anyplot.ai")
    + theme_minimal()
    + anyplot_theme
)

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in")
