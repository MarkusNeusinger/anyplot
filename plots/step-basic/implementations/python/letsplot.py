"""anyplot.ai
step-basic: Basic Step Plot
Library: letsplot 4.11.0 | Python 3.13.14
Quality: pending | Updated: 2026-07-25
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
    geom_point,
    geom_step,
    ggplot,
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
    scale_x_continuous,
    theme,
    theme_minimal,
)


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"
BRAND = "#009E73"  # Imprint palette position 1 — always first series

# Column names
MONTH = "Month"  # role: x
CUMULATIVE_SALES = "Cumulative Sales ($K)"  # role: y

# Data - monthly sales (in thousands) accumulated over one year
df = pd.DataFrame({MONTH: range(1, 13), CUMULATIVE_SALES: [45, 52, 48, 61, 55, 72, 68, 75, 82, 78, 91, 95]})
df[CUMULATIVE_SALES] = df[CUMULATIVE_SALES].cumsum()

# Plot
plot = (
    ggplot(df, aes(x=MONTH, y=CUMULATIVE_SALES))
    + geom_step(color=BRAND, size=2, direction="hv")
    + geom_point(
        color=BRAND,
        size=5,
        tooltips=layer_tooltips().line(f"Month|@{{{MONTH}}}").line(f"Cumulative sales|$@{{{CUMULATIVE_SALES}}} K"),
    )
    + labs(title="step-basic · python · letsplot · anyplot.ai")
    + scale_x_continuous(breaks=df[MONTH].tolist())
    + ggsize(800, 450)
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid_major_x=element_blank(),
        panel_grid_major_y=element_line(color=GRID, size=0.3),
        panel_grid_minor=element_blank(),
        panel_border=element_blank(),
        axis_title=element_text(color=INK, size=12),
        axis_text=element_text(color=INK_SOFT, size=10),
        axis_line_x=element_line(color=INK_SOFT),
        axis_line_y=element_line(color=INK_SOFT),
        plot_title=element_text(color=INK, size=16),
    )
)

# Save PNG (scale 4x to get 3200 x 1800 px) and interactive HTML
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
