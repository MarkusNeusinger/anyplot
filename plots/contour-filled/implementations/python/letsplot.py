"""anyplot.ai
contour-filled: Filled Contour Plot
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-21
"""

import math
import os
from itertools import pairwise

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_contour,
    geom_contourf,
    ggplot,
    ggsave,
    ggsize,
    guide_colorbar,
    labs,
    scale_fill_gradientn,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)
from scipy.interpolate import RectBivariateSpline


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: imprint_seq fields ramp (filled contours), (position, hex) stops per theme
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    if not math.isfinite(t):
        return "none"
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Columns: set these to your table's column names
EAST = "Distance east (km)"  # role: x
NORTH = "Distance north (km)"  # role: y
ELEVATION = "Elevation (m)"  # role: z

# Constants
BAND_STEP = 250  # band height in m; band edges lie at round multiples of it
REFINE = 4  # grid refinement factor for the cubic interpolation

# Data: replace this block with your own table, for example df = pd.read_csv("terrain.csv")
# Topographic elevation map on a 60 x 60 grid, in km and meters
n_points = 60
x = np.linspace(0, 50, n_points)
y = np.linspace(0, 50, n_points)
X, Y = np.meshgrid(x, y)

# Main peak (2500 m), secondary peak (1800 m), valley depression, diagonal ridge
peak1 = 2500 * np.exp(-((X - 15) ** 2 + (Y - 20) ** 2) / 50)
peak2 = 1800 * np.exp(-((X - 35) ** 2 + (Y - 35) ** 2) / 40)
valley = 800 - 600 * np.exp(-((X - 25) ** 2 + (Y - 10) ** 2) / 60)
ridge = 400 * np.exp(-((X - Y) ** 2) / 100)
Z = peak1 + peak2 + valley + ridge

# Band edges at round levels; hold the field at the centers of the lowest and highest band
z_lo = math.floor(Z.min() / BAND_STEP) * BAND_STEP + BAND_STEP / 2
z_hi = math.ceil(Z.max() / BAND_STEP) * BAND_STEP - BAND_STEP / 2

# Refine the grid by cubic interpolation so the band boundaries are smooth curves
x_fine = np.linspace(x.min(), x.max(), n_points * REFINE)
y_fine = np.linspace(y.min(), y.max(), n_points * REFINE)
Z_fine = RectBivariateSpline(y, x, np.clip(Z, z_lo, z_hi), kx=3, ky=3)(y_fine, x_fine)
X_fine, Y_fine = np.meshgrid(x_fine, y_fine)

df = pd.DataFrame({EAST: X_fine.flatten(), NORTH: Y_fine.flatten(), ELEVATION: np.clip(Z_fine, z_lo, z_hi).flatten()})

# Plot
# Band edges at round levels, recovered from the held field: lowest and highest band centers sit half a band inside
edge_lo = math.floor(df[ELEVATION].min() / BAND_STEP) * BAND_STEP
edge_hi = math.ceil(df[ELEVATION].max() / BAND_STEP) * BAND_STEP
n_bands = round((edge_hi - edge_lo) / BAND_STEP)
# Stepped ramp: one flat color per band, sampled at the band centers of the fields ramp
step_colors = [ramp_color(SEQ_FIELDS, (min(int(k / 255 * n_bands), n_bands - 1) + 0.5) / n_bands) for k in range(256)]
label_every = 2 * BAND_STEP
label_breaks = list(np.arange(math.ceil(edge_lo / label_every) * label_every, edge_hi, label_every))

plot = (
    ggplot(df, aes(x=EAST, y=NORTH, z=ELEVATION))
    + geom_contourf(aes(fill="..level.."), binwidth=BAND_STEP)
    + geom_contour(color="white", size=0.3, alpha=0.5, binwidth=BAND_STEP)
    + scale_fill_gradientn(
        colors=step_colors,
        name=ELEVATION,
        limits=[edge_lo, edge_hi],
        breaks=label_breaks,
        guide=guide_colorbar(barheight=300, nbin=n_bands),
        format=",d",
    )
    + scale_x_continuous(expand=[0, 0])
    + scale_y_continuous(expand=[0, 0])
    + labs(x=EAST, y=NORTH, title="contour-filled · python · letsplot · anyplot.ai")
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_border=element_blank(),
        panel_grid=element_blank(),
        axis_line=element_line(color=INK_SOFT),
        axis_ticks=element_line(color=INK_SOFT),
        axis_title=element_text(size=14, color=INK),
        axis_text=element_text(size=12, color=INK_SOFT),
        plot_title=element_text(size=18, color=INK),
        legend_text=element_text(size=12, color=INK_SOFT),
        legend_title=element_text(size=14, color=INK),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
    )
    + ggsize(800, 450)
)

# Save PNG (scale=4 gives 3200x1800) and interactive HTML
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
