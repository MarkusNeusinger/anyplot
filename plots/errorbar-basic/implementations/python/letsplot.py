"""anyplot.ai
errorbar-basic: Basic Error Bar Plot
Library: letsplot 4.11.0 | Python 3.13.14
Quality: pending | Updated: 2026-06-30
"""

import os

import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_errorbar,
    geom_point,
    ggplot,
    ggsave,
    ggsize,
    labs,
    theme,
    theme_minimal,
)


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"  # INK at 15 %

# Imprint palette: position 1 for the single series
BRAND = "#009E73"

# Columns: set these to your table's column names
GROUP = "Experimental Group"  # role: x
VALUE = "Measured Value (mg/dL)"  # role: y
ERROR = "Error (±mg/dL)"  # role: error

# Data: replace this block with your own table, for example df = pd.read_csv("measurements.csv")
# Clinical measurements comparing a control with four treatment groups
df = pd.DataFrame(
    {
        GROUP: ["Control", "Treatment A", "Treatment B", "Treatment C", "Treatment D"],
        VALUE: [45.2, 52.8, 61.3, 48.7, 55.1],
        ERROR: [4.5, 6.2, 5.8, 3.9, 7.1],
    }
)

# Plot
LOWER, UPPER = "lower", "upper"
df[LOWER] = df[VALUE] - df[ERROR]
df[UPPER] = df[VALUE] + df[ERROR]

anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    panel_border=element_blank(),
    panel_grid_major_x=element_blank(),
    panel_grid_minor=element_blank(),
    panel_grid_major_y=element_line(color=GRID, size=0.3),
    axis_line=element_line(color=INK_SOFT),
    axis_ticks=element_line(color=INK_SOFT),
    axis_title=element_text(color=INK, size=12),
    axis_text=element_text(color=INK_SOFT, size=10),
    plot_title=element_text(color=INK, size=16),
)

plot = (
    ggplot(df, aes(x=GROUP, y=VALUE))
    + geom_errorbar(aes(ymin=LOWER, ymax=UPPER), color=BRAND, width=0.3, size=1.5)
    + geom_point(color=BRAND, size=6)
    + labs(title="errorbar-basic · python · letsplot · anyplot.ai")
    + theme_minimal()
    + anyplot_theme
    + ggsize(800, 450)
)

# Save
ggsave(plot, f"plot-{THEME}.png", scale=4, path=".")
ggsave(plot, f"plot-{THEME}.html", path=".")
