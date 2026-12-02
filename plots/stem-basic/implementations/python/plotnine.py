""" anyplot.ai
stem-basic: Basic Stem Plot
Library: plotnine 0.15.9 | Python 3.14.10
Quality: 82/100 | Updated: 2026-12-02
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    element_line,
    element_rect,
    element_text,
    geom_hline,
    geom_point,
    geom_segment,
    ggplot,
    labs,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: single series, so the first position
BRAND = "#009E73"

# Columns: set these to your table's column names
SAMPLE = "Sample Index"  # role: x
AMPLITUDE = "Amplitude (normalized)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("signal.csv")
np.random.seed(42)
n = 30
t = np.arange(n)
df = pd.DataFrame({SAMPLE: t, AMPLITUDE: np.exp(-t / 12.0) * np.cos(0.55 * t)})

# Plot: reads only df and the constants above
df["baseline"] = 0.0

plot = (
    ggplot(df, aes(x=SAMPLE))
    + geom_hline(yintercept=0, color=INK_SOFT, size=0.5)
    + geom_segment(aes(x=SAMPLE, xend=SAMPLE, y="baseline", yend=AMPLITUDE), color=BRAND, size=1.0)
    + geom_point(aes(y=AMPLITUDE), color=BRAND, size=3.0, stroke=0.5)
    + labs(y=AMPLITUDE, title="stem-basic · python · plotnine · anyplot.ai")
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        text=element_text(size=7, color=INK),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        plot_title=element_text(size=12, color=INK),
        panel_grid_major_y=element_line(color=INK, size=0.3, alpha=0.10),
        panel_grid_major_x=element_line(color=INK, size=0.0, alpha=0.0),
        panel_grid_minor=element_line(color=INK, size=0.2, alpha=0.05),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
