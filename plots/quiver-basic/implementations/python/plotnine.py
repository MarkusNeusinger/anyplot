""" anyplot.ai
quiver-basic: Basic Quiver Plot
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 82/100 | Updated: 2027-01-02
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    arrow,
    coord_equal,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_segment,
    ggplot,
    labs,
    scale_color_gradientn,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp for colored marks, as (position, hex) stops
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
FILL_SHARE = 0.85  # the longest arrow spans this share of the grid spacing

# Columns: set these to your table's column names
X = "East (km)"  # role: x
Y = "North (km)"  # role: y
U = "East component"  # role: u
V = "North component"  # role: v

# Data: replace this block with your own table, for example df = pd.read_csv("field.csv")
grid = np.linspace(-3, 3, 13)
gx, gy = np.meshgrid(grid, grid)
df = pd.DataFrame({X: gx.ravel(), Y: gy.ravel(), U: -gy.ravel(), V: gx.ravel()})  # counter-clockwise rotation

# Plot: reads only df and the constants above
MAGNITUDE = "Magnitude"
df[MAGNITUDE] = np.hypot(df[U], df[V])

# One scale for the whole field: arrow length proportional to magnitude, longest arrow shorter than the spacing
spacing = min(np.diff(np.sort(df[X].unique())).min(), np.diff(np.sort(df[Y].unique())).min())
scale = FILL_SHARE * spacing / df[MAGNITUDE].max()
df["xend"] = df[X] + df[U] * scale
df["yend"] = df[Y] + df[V] * scale

anyplot_theme = theme(
    figure_size=(6, 6),
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG),
    panel_grid_major=element_line(color=INK, size=0.3, alpha=0.15),
    panel_grid_minor=element_line(color=INK, size=0.2, alpha=0.05),
    panel_border=element_blank(),
    axis_title=element_text(color=INK, size=10),
    axis_text=element_text(color=INK_SOFT, size=8),
    axis_line=element_line(color=INK_SOFT),
    plot_title=element_text(color=INK, size=12, weight="bold"),
    legend_background=element_rect(fill=ELEVATED_BG, color="none"),
    legend_key=element_rect(fill=ELEVATED_BG, color="none"),
    legend_text=element_text(color=INK_SOFT, size=8),
    legend_title=element_text(color=INK, size=8),
    legend_box_margin=0,
    legend_box_spacing=0.05,
    plot_margin=0.01,
)

# A zero vector has no direction, so it gets no arrow
moving = df[df[MAGNITUDE] > 0]

plot = (
    ggplot(moving, aes(x=X, y=Y, xend="xend", yend="yend", color=MAGNITUDE))
    + geom_segment(arrow=arrow(angle=22, length=0.05, type="closed"), size=0.8)
    + scale_color_gradientn(colors=[c for _, c in SEQ_MARKS], values=[p for p, _ in SEQ_MARKS])
    + labs(title="quiver-basic · python · plotnine · anyplot.ai")
    + theme_minimal()
    + anyplot_theme
    + coord_equal()
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in", verbose=False)
