""" anyplot.ai
quiver-basic: Basic Quiver Plot
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 83/100 | Updated: 2027-01-02
"""

import os
from itertools import pairwise

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    arrow,
    coord_fixed,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_segment,
    gggrid,
    ggplot,
    ggsize,
    labs,
    layer_tooltips,
    scale_color_gradientn,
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

# Imprint sequential ramp for marks (single-polarity magnitude), as (position, hex) stops
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Columns: set these to your table's column names
X = "X Position (m)"  # role: x
Y = "Y Position (m)"  # role: y
U = "u (m/s)"  # role: u
V = "v (m/s)"  # role: v
MAGNITUDE = "Magnitude (m/s)"  # role: extra
X_END = "x end"  # role: extra
Y_END = "y end"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("field.csv")
# 2D rotation vector field on a 15 x 15 grid: u = -y, v = x (circular flow)
grid = np.linspace(-3, 3, 15)
gx, gy = np.meshgrid(grid, grid)
df = pd.DataFrame({X: gx.ravel(), Y: gy.ravel(), U: -gy.ravel(), V: gx.ravel()})

# Plot
ARROW_HEAD = 4.0  # head length, lets-plot units
ARROW_SHAFT = 0.7  # shaft width, lets-plot units
df[MAGNITUDE] = np.hypot(df[U], df[V])

# One length scale for the whole field: the longest arrow takes 80 % of the grid spacing
spacing = np.diff(np.sort(df[X].unique())).min()
scale_factor = 0.8 * spacing / df[MAGNITUDE].max()
df[X_END] = df[X] + df[U] * scale_factor
df[Y_END] = df[Y] + df[V] * scale_factor

anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    panel_grid_major=element_line(color=GRID, size=0.3),
    panel_grid_minor=element_blank(),
    axis_title=element_text(color=INK, size=12),
    axis_text=element_text(color=INK_SOFT, size=10),
    axis_line=element_line(color=INK_SOFT),
    plot_title=element_text(color=INK, size=16),
    legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
    legend_text=element_text(color=INK_SOFT, size=10),
    legend_title=element_text(color=INK, size=12),
)

segment_tooltips = (
    layer_tooltips()
    .line(f"Position|(@{{{X}}}, @{{{Y}}})")
    .line(f"u, v|(@{{{U}}}, @{{{V}}})")
    .line(f"{MAGNITUDE}|@{{{MAGNITUDE}}}")
)

plot = (
    ggplot(df, aes(x=X, y=Y, xend=X_END, yend=Y_END, color=MAGNITUDE))
    + geom_segment(arrow=arrow(angle=20, length=ARROW_HEAD, type="closed"), size=ARROW_SHAFT, tooltips=segment_tooltips)
    + scale_color_gradientn(colors=[ramp_color(SEQ_MARKS, k / 255) for k in range(256)])
    + coord_fixed()
    + labs(title="quiver-basic · python · letsplot · anyplot.ai")
    + theme_minimal()
    + anyplot_theme
    + theme(legend_position="bottom")
)

# One-panel grid in the page color paints the strips the fixed aspect leaves (square canvas, 2400 x 2400 px)
plot = gggrid([plot]) + ggsize(600, 600) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

# Save PNG (scale 4x to get 2400 x 2400 px) and HTML
ggsave(plot, filename=f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, filename=f"plot-{THEME}.html", path=".")
