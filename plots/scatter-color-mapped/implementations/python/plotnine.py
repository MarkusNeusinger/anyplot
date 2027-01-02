"""anyplot.ai
scatter-color-mapped: Color-Mapped Scatter Plot
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-11-09
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_point,
    ggplot,
    guide_colorbar,
    labs,
    scale_fill_gradientn,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp for marks (colored points on the page), (position, hex) stops per theme
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Columns: set these to your table's column names
X_POSITION = "X Position (m)"  # role: x
Y_POSITION = "Y Position (m)"  # role: y
MOISTURE = "Soil moisture (%)"  # role: color

# Data: soil moisture readings across a sensor grid; replace with e.g. df = pd.read_csv("sensors.csv")
np.random.seed(42)
n = 150
x = np.random.uniform(0, 100, n)
y = np.random.uniform(0, 100, n)
# Spatial pattern: warmer toward the upper right
moisture = 20 + 0.15 * x + 0.1 * y + np.random.normal(0, 3, n)
df = pd.DataFrame({X_POSITION: x, Y_POSITION: y, MOISTURE: moisture})

# Plot: reads only df and the constants above
plot = (
    ggplot(df, aes(x=X_POSITION, y=Y_POSITION, fill=MOISTURE))
    + geom_point(shape="o", size=3.2, stroke=0.3, color=INK)
    + scale_fill_gradientn(
        colors=[c for _, c in SEQ_MARKS], values=[p for p, _ in SEQ_MARKS], guide=guide_colorbar(nbin=100)
    )
    + labs(title="scatter-color-mapped · python · plotnine · anyplot.ai")
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        text=element_text(size=7, color=INK),
        plot_title=element_text(size=12, color=INK),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_grid_major=element_line(color=INK, size=0.3, alpha=0.15),
        panel_grid_minor=element_blank(),
        axis_line=element_line(color=INK_SOFT, size=0.5),
        legend_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        legend_title=element_text(size=9, color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_key_height=110,
        legend_key_width=12,
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
