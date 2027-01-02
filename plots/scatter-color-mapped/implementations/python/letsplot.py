"""anyplot.ai
scatter-color-mapped: Color-Mapped Scatter Plot
Library: letsplot 4.11.0 | Python 3.14.11
Quality: pending | Updated: 2027-01-02
"""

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
    geom_point,
    ggplot,
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
    scale_fill_gradientn,
    theme,
    theme_minimal,
)


LetsPlot.setup_html()

# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
# element_line has no alpha argument; lets-plot reads the alpha from an rgba() color
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"  # INK at 15 %

# Imprint sequential marks ramp (colored points sit on the page), (position, hex) stops per theme
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Columns: set these to your table's column names
X = "X coordinate (m)"  # role: x
Y = "Y coordinate (m)"  # role: y
MOISTURE = "Soil moisture (%)"  # role: color

# Data: replace this block with your own table, for example df = pd.read_csv("readings.csv")
rng = np.random.default_rng(42)
n_points = 150
n_a = n_points // 3
n_b = n_points // 3
n_c = n_points - n_a - n_b

# Three spatial clusters of sensors
x = np.concatenate([rng.normal(20, 8, n_a), rng.normal(50, 10, n_b), rng.normal(75, 6, n_c)])
y = np.concatenate([rng.normal(30, 10, n_a), rng.normal(60, 12, n_b), rng.normal(40, 8, n_c)])

# Soil moisture rising across the site (about 10 to 38 %), plus sensor noise
gradient = 0.2 * x + 0.15 * y
moisture = 10 + 28 * (gradient - gradient.min()) / (gradient.max() - gradient.min()) + rng.normal(0, 2, n_points)

df = pd.DataFrame({X: x, Y: y, MOISTURE: moisture})

# Plot: reads only df and the constants above
anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    panel_grid_major=element_line(color=GRID, size=0.3),
    panel_grid_minor=element_blank(),
    panel_border=element_blank(),
    axis_title=element_text(color=INK, size=12),
    axis_text=element_text(color=INK_SOFT, size=10),
    axis_line=element_line(color=INK_SOFT, size=0.5),
    plot_title=element_text(color=INK, size=16),
    legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
    legend_text=element_text(color=INK_SOFT, size=10),
    legend_title=element_text(color=INK, size=12),
)

# Opaque filled circles take exactly the bar's color; the thin outline keeps overlapping points apart
plot = (
    ggplot(df, aes(x=X, y=Y, fill=MOISTURE))
    + geom_point(
        shape=21,
        size=4,
        stroke=0.6,
        color=INK_SOFT,
        tooltips=layer_tooltips().line(f"{X}|@{{{X}}}").line(f"{Y}|@{{{Y}}}").line(f"{MOISTURE}|@{{{MOISTURE}}}"),
    )
    + scale_fill_gradientn(colors=[ramp_color(SEQ_MARKS, k / 255) for k in range(256)], name=MOISTURE)
    + labs(title="scatter-color-mapped · python · letsplot · anyplot.ai")
    + theme_minimal()
    + anyplot_theme
    + ggsize(800, 450)
)

# Save PNG (scale 4x = 3200 x 1800 px) and interactive HTML
ggsave(plot, filename=f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, filename=f"plot-{THEME}.html", path=".")
