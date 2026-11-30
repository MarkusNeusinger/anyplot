"""anyplot.ai
heatmap-stripes-climate: Climate Warming Stripes
Library: plotnine 0.15.4 | Python 3.13.13
Quality: pending | Updated: 2026-06-02
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    element_rect,
    element_text,
    geom_tile,
    ggplot,
    guides,
    labs,
    scale_fill_gradient2,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_void,
)


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint diverging ramp for fields: red (warm) and blue (cold) poles, the page as midpoint
DIV_MID_FIELDS = PAGE_BG
WARM, COLD = IMPRINT_PALETTE[4], IMPRINT_PALETTE[2]

# Columns
YEAR = "Year"  # role: year
ANOMALY = "Temperature anomaly (°C)"  # role: anomaly

# Data: replace this block with your own table, for example df = pd.read_csv("anomalies.csv")
np.random.seed(42)
years = np.arange(1850, 2025)
n_years = len(years)

base_trend = np.linspace(-0.3, 0.2, n_years)
acceleration = np.maximum(years - 1980, 0).astype(float) ** 1.6 * 0.0008
anomaly = base_trend + acceleration + np.random.normal(0, 0.08, n_years)
anomaly -= np.mean(anomaly[(years >= 1961) & (years <= 1990)])

df = pd.DataFrame({YEAR: years, ANOMALY: anomaly})

# Plot
vmax = df[ANOMALY].abs().max()

title = "heatmap-stripes-climate · python · plotnine · anyplot.ai"
n = len(title)
title_size = round(12 * (67 / n)) if n > 67 else 12

plot = (
    ggplot(df, aes(x=YEAR, y=1, fill=ANOMALY))
    + geom_tile(aes(width=1, height=1))
    + scale_fill_gradient2(low=COLD, mid=DIV_MID_FIELDS, high=WARM, midpoint=0, limits=(-vmax, vmax))
    + scale_x_continuous(expand=(0, 0))
    + scale_y_continuous(expand=(0, 0))
    + guides(fill=False)
    + labs(title=title)
    + theme_void()
    + theme(
        figure_size=(8, 4.5),
        plot_title=element_text(size=title_size, ha="center", weight="bold", color=INK, margin={"b": 10}),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        plot_margin_top=0.03,
        plot_margin_right=0,
        plot_margin_bottom=0,
        plot_margin_left=0,
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
