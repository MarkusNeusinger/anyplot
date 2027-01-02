"""anyplot.ai
contour-basic: Basic Contour Plot
Library: letsplot 4.11.0 | Python 3.14.11
Quality: pending | Updated: 2027-01-02
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    coord_fixed,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_contour,
    geom_contourf,
    gggrid,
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

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint diverging ramp for fields: the midpoint is the page color
DIV_MID_FIELDS = PAGE_BG

# Constants
X_COORD = "Easting (km)"  # role: x
Y_COORD = "Northing (km)"  # role: y
HEIGHT = "Elevation (km)"  # role: z

# Data: terrain elevation with two hills and a hollow on a regular grid
grid = np.linspace(-3, 3, 100)
X, Y = np.meshgrid(grid, grid)
Z = (
    np.exp(-((X - 1) ** 2 + (Y - 1) ** 2))
    + 0.7 * np.exp(-((X + 1) ** 2 + (Y + 1) ** 2))
    - 0.3 * np.exp(-(X**2 + (Y - 1.5) ** 2) / 0.5)
)
df = pd.DataFrame({X_COORD: X.flatten(), Y_COORD: Y.flatten(), HEIGHT: Z.flatten()})

# Plot
# Contour input: the stat breaks at multiples of the bin width, so shifting the field by half a
# band puts the isolines at -0.05, 0.05, 0.15 ... and makes the reported level the band's mid-value
# (-0.10 in the hollow, 0.00 on flat ground). A frame of points just below every value, one grid
# step outside the axes, closes the outermost band.
span = df[HEIGHT].max() - df[HEIGHT].min()
magnitude = 10 ** np.floor(np.log10(span / 10))
BAND_STEP = magnitude * min((1, 2, 5, 10), key=lambda m: abs(m - span / 10 / magnitude))  # a round step, about 10 bands
field = df.dropna().pivot(index=Y_COORD, columns=X_COORD, values=HEIGHT)
xs, ys = field.columns.to_numpy(), field.index.to_numpy()
shifted = np.pad(field.to_numpy() + BAND_STEP / 2, 1, constant_values=np.nanmin(field.to_numpy()) - BAND_STEP / 2)
xs_pad = np.r_[2 * xs[0] - xs[1], xs, 2 * xs[-1] - xs[-2]]
ys_pad = np.r_[2 * ys[0] - ys[1], ys, 2 * ys[-1] - ys[-2]]
contour_df = pd.DataFrame(
    {X_COORD: np.tile(xs_pad, len(ys_pad)), Y_COORD: np.repeat(ys_pad, len(xs_pad)), HEIGHT: shifted.flatten()}
).dropna()
level_breaks = np.arange(-BAND_STEP, np.nanmax(shifted), 2 * BAND_STEP).tolist()

title = "contour-basic · python · letsplot · anyplot.ai"

plot = (
    ggplot(contour_df, aes(x=X_COORD, y=Y_COORD, z=HEIGHT))
    + geom_contourf(
        aes(fill="..level.."),
        binwidth=BAND_STEP,
        tooltips=layer_tooltips().format("^fill", ".2f").line(f"{HEIGHT}|^fill"),
    )
    + geom_contour(color=INK, size=0.4, alpha=0.35, binwidth=BAND_STEP, tooltips="none")
    + scale_fill_gradient2(
        low="#AE3030",
        mid=DIV_MID_FIELDS,
        high="#4467A3",
        midpoint=0,
        name=HEIGHT,
        breaks=level_breaks,
        limits=[-BAND_STEP, np.nanmax(shifted)],
        format=".2f",
    )
    + coord_fixed(xlim=[xs.min(), xs.max()], ylim=[ys.min(), ys.max()])
    + labs(title=title)
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_border=element_blank(),
        panel_grid_major=element_line(color=GRID, size=0.3),
        panel_grid_minor=element_blank(),
        axis_line=element_line(color=INK_SOFT, size=0.5),
        axis_ticks=element_line(color=INK_SOFT),
        axis_title=element_text(size=12, color=INK),
        axis_text=element_text(size=10, color=INK_SOFT),
        plot_title=element_text(size=16, color=INK),
        legend_position="bottom",
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_title=element_text(size=12, color=INK),
    )
)

# The fixed aspect narrows the plot box, so a one-panel grid paints the whole square canvas
plot = gggrid([plot]) + ggsize(600, 600) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
