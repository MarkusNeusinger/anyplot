"""anyplot.ai
ecdf-basic: Basic ECDF Plot
Library: plotnine 0.15.7 | Python 3.13.14
Quality: pending | Updated: 2026-06-25
"""

import os
import sys

import numpy as np
import pandas as pd


# Avoid shadowing the plotnine library when this file is run directly
_cwd = os.getcwd()
sys.path = [p for p in sys.path if os.path.abspath(p) != _cwd]

from plotnine import (  # noqa: E402
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    ggplot,
    ggsave,
    labs,
    scale_x_continuous,
    scale_y_continuous,
    stat_ecdf,
    theme,
    theme_minimal,
)


# Theme tokens (Imprint palette)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BRAND = "#009E73"  # Imprint palette position 1

TITLE = "ecdf-basic · python · plotnine · anyplot.ai"

# Column constants
SCORE = "Test Score (points)"  # role: values

# Data: test scores — normal distribution
np.random.seed(42)
df = pd.DataFrame({SCORE: np.random.randn(200) * 15 + 50})

# Plot — stat_ecdf computes the step function via plotnine's stat layer
plot = (
    ggplot(df, aes(x=SCORE))
    + stat_ecdf(geom="step", color=BRAND, size=1.1)
    + labs(y="Cumulative Proportion", title=TITLE)
    + scale_x_continuous(expand=(0.01, 0))
    + scale_y_continuous(limits=(0, 1), breaks=np.arange(0, 1.1, 0.1), expand=(0.01, 0))
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_border=element_blank(),
        panel_grid_major=element_line(color=INK, size=0.3, alpha=0.15),
        panel_grid_minor=element_blank(),
        axis_line=element_line(color=INK_SOFT, size=0.6),
        axis_ticks=element_line(color=INK_SOFT, size=0.5),
        text=element_text(color=INK, size=7),
        plot_title=element_text(color=INK, size=12, weight="medium", ha="left"),
        axis_title=element_text(color=INK, size=10),
        axis_text=element_text(color=INK_SOFT, size=8),
    )
)

ggsave(plot, filename=f"plot-{THEME}.png", dpi=400, width=8, height=4.5)
