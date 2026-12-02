"""anyplot.ai
contour-basic: Basic Contour Plot
Library: plotnine 0.15.7 | Python 3.13.14
Quality: pending | Created: 2026-06-25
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
    geom_label,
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

# Imprint sequential ramp for fields (colored cells fill the plot)
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
LINE_COLOR = "#FFFDF6" if THEME == "light" else "#F0EFE8"

# Constants
LEVEL_STEP = 2.0  # hPa between neighbouring isolines
LABEL_EVERY = 2  # every n-th isoline carries its value

# Columns: set these to your table's column names
LONGITUDE = "Longitude (°E)"  # role: x
LATITUDE = "Latitude (°N)"  # role: y
PRESSURE = "Pressure (hPa)"  # role: z

# Data: replace this block with your own table, for example df = pd.read_csv("pressure.csv")
lon, lat = np.meshgrid(np.linspace(-10, 10, 100), np.linspace(-8, 8, 100))
df = pd.DataFrame(
    {
        LONGITUDE: lon.ravel(),
        LATITUDE: lat.ravel(),
        PRESSURE: (
            1013.0
            + 12.0 * np.exp(-((lon - 3) ** 2 + (lat - 2) ** 2) / 8)
            + 7.0 * np.exp(-((lon + 5) ** 2 + (lat + 3) ** 2) / 10)
            - 5.0 * np.exp(-((lon - 1) ** 2 + (lat + 5) ** 2) / 4)
        ).ravel(),
    }
)

# Plot: reads only df and the constants above
grid = df.pivot_table(index=LATITUDE, columns=LONGITUDE, values=PRESSURE)
xs, ys, zs = grid.columns.to_numpy(), grid.index.to_numpy(), grid.to_numpy()

# Isolines at evenly stepped levels (plotnine has no geom_contour)
levels = np.arange(np.ceil(np.nanmin(zs) / LEVEL_STEP) * LEVEL_STEP, np.nanmax(zs), LEVEL_STEP)
generator = contourpy.contour_generator(x=xs, y=ys, z=zs)
paths, labels = [], []
for k, level in enumerate(levels):
    lines = [np.asarray(s) for s in generator.lines(level) if len(s) >= 2]
    paths += [pd.DataFrame({LONGITUDE: s[:, 0], LATITUDE: s[:, 1], "group": f"{k}-{j}"}) for j, s in enumerate(lines)]
    # Label every n-th level on its longest line, at a spot that moves along the lines level by level
    if k % LABEL_EVERY == 0 and lines:
        longest = max(lines, key=len)
        at = longest[int(len(longest) * (0.25 + 0.5 * ((k // LABEL_EVERY) % 3) / 2))]
        labels.append({LONGITUDE: at[0], LATITUDE: at[1], "label": f"{level:.0f}"})
path_df = pd.concat(paths, ignore_index=True)
label_df = pd.DataFrame(labels)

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
    legend_text=element_text(color=INK_SOFT, size=8),
    legend_title=element_text(color=INK, size=10),
    legend_key=element_rect(fill=ELEVATED_BG, color="none"),
)

plot = (
    ggplot()
    + geom_raster(df, aes(x=LONGITUDE, y=LATITUDE, fill=PRESSURE))
    + geom_path(path_df, aes(x=LONGITUDE, y=LATITUDE, group="group"), color=LINE_COLOR, size=0.7, alpha=0.85)
    + geom_label(
        label_df,
        aes(x=LONGITUDE, y=LATITUDE, label="label"),
        color=INK,
        fill=ELEVATED_BG,
        size=7,
        label_size=0,
        alpha=0.9,
    )
    + scale_fill_gradientn(colors=[c for _, c in SEQ_FIELDS], values=[p for p, _ in SEQ_FIELDS])
    + scale_x_continuous(expand=(0, 0))
    + scale_y_continuous(expand=(0, 0))
    + labs(title="contour-basic · python · plotnine · anyplot.ai")
    + theme_minimal()
    + anyplot_theme
)

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in")
