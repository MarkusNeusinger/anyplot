""" anyplot.ai
ecdf-basic: Basic ECDF Plot
Library: letsplot 4.11.0 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-02
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    ggplot,
    ggsize,
    labs,
    layer_tooltips,
    scale_y_continuous,
    stat_ecdf,
    theme,
    theme_minimal,
)
from lets_plot.export import ggsave


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
# element_line has no alpha argument; lets-plot reads the alpha from an rgba() color
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette, first series
BRAND = "#009E73"

TITLE = "ecdf-basic · python · letsplot · anyplot.ai"

# Columns
RESPONSE_TIME = "Response Time (ms)"  # role: values

# Data: web service response times (ms), a fast cached path plus a compute-bound cluster
np.random.seed(42)
df = pd.DataFrame(
    {
        RESPONSE_TIME: np.concatenate(
            [np.random.exponential(scale=50, size=150), np.random.normal(loc=200, scale=30, size=50)]
        )
    }
)

# Plot
plot = (
    ggplot(df, aes(x=RESPONSE_TIME))
    + stat_ecdf(
        geom="step",
        color=BRAND,
        size=1.5,
        tooltips=layer_tooltips().line(f"Response time: @{{{RESPONSE_TIME}}}{{,.0f}} ms"),
    )
    + labs(x=RESPONSE_TIME, y="Cumulative Proportion", title=TITLE)
    + scale_y_continuous(limits=[0, 1], breaks=[0, 0.25, 0.5, 0.75, 1.0])
    + ggsize(800, 450)
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid_major=element_line(color=GRID, size=0.3),
        panel_grid_minor=element_blank(),
        axis_line=element_line(color=INK_SOFT, size=0.6),
        axis_ticks=element_line(color=INK_SOFT, size=0.5),
        axis_text=element_text(size=10, color=INK_SOFT),
        axis_title=element_text(size=12, color=INK),
        plot_title=element_text(size=16, color=INK),
        plot_margin=[10, 10, 10, 10],
    )
)

# Save
ggsave(plot, filename=f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, filename=f"plot-{THEME}.html", path=".")
