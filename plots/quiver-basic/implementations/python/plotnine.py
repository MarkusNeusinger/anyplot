"""anyplot.ai
quiver-basic: Basic Quiver Plot
Library: plotnine 0.15.7 | Python 3.13.14
Quality: pending | Updated: 2026-07-24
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

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for marks (single-polarity magnitude), low -> high
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
FILL_OF_CELL = 0.85  # longest arrow spans this share of the grid spacing, so it stays clear of its neighbor

# Columns: set these to your table's column names
X = "East (km)"  # role: x
Y = "North (km)"  # role: y
U = "East component (km/h)"  # role: u
V = "North component (km/h)"  # role: v

# Data: replace this block with your own table, for example df = pd.read_csv("field.csv")
# 13x13 grid of a counter-clockwise rotation field: u = -y, v = x
axis_values = np.linspace(-3, 3, 13)
grid_x, grid_y = np.meshgrid(axis_values, axis_values)
df = pd.DataFrame({X: grid_x.flatten(), Y: grid_y.flatten(), U: -grid_y.flatten(), V: grid_x.flatten()})

# Plot: reads only df and the constants above
magnitude = np.hypot(df[U], df[V])
spacing = np.diff(np.sort(df[X].unique())).min()
# One scale for the whole field: arrow length is proportional to magnitude
scale = FILL_OF_CELL * spacing / magnitude.max()
segments = pd.DataFrame(
    {X: df[X], Y: df[Y], "x_end": df[X] + df[U] * scale, "y_end": df[Y] + df[V] * scale, "Magnitude (km/h)": magnitude}
)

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
    legend_title=element_text(color=INK, size=9),
    legend_box_margin=0,
    legend_margin=6,
    legend_box_spacing=0.05,
    plot_margin=0.01,
)

plot = (
    ggplot(segments, aes(x=X, y=Y, xend="x_end", yend="y_end", color="Magnitude (km/h)"))
    + geom_segment(arrow=arrow(length=0.12, type="closed"), size=1.0)
    + scale_color_gradientn(colors=[c for _, c in SEQ_MARKS], values=[p for p, _ in SEQ_MARKS])
    + labs(title="quiver-basic · python · plotnine · anyplot.ai", color="Magnitude\n(km/h)")
    + theme_minimal()
    + anyplot_theme
    + coord_equal()
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in", verbose=False)
