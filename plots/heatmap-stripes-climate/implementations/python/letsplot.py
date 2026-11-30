"""anyplot.ai
heatmap-stripes-climate: Climate Warming Stripes
Library: letsplot 4.10.1 | Python 3.13.13
Quality: pending | Updated: 2026-06-02
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_rect,
    element_text,
    geom_tile,
    ggplot,
    ggsize,
    labs,
    layer_tooltips,
    scale_fill_gradient2,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_void,
)
from lets_plot.export import ggsave


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"

# Imprint palette: diverging ends, cold = blue and warm = red (semantic exception for climate data)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
COLD, WARM = IMPRINT_PALETTE[2], IMPRINT_PALETTE[4]

# Columns: set these to your table's column names
YEAR = "Year"  # role: year
ANOMALY = "Anomaly (°C)"  # role: anomaly
BAND = "Band"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("anomalies.csv")
# Synthetic global temperature anomalies (1850-2024) relative to the 1961-1990 baseline
np.random.seed(42)
years = np.arange(1850, 2025)
baseline_trend = np.where(
    years < 1910,
    -0.3 + (years - 1850) * 0.002,
    np.where(years < 1970, -0.15 + (years - 1910) * 0.002, -0.03 + (years - 1970) * 0.018),
)
anomalies = baseline_trend + np.random.normal(0, 0.08, len(years))
baseline_mask = (years >= 1961) & (years <= 1990)
anomalies = anomalies - anomalies[baseline_mask].mean()
df = pd.DataFrame({YEAR: years, ANOMALY: np.round(anomalies, 3), BAND: 0})

# Plot
vmax = df[ANOMALY].abs().max()

# Title fontsize: scale linearly from 16px baseline at 67 chars
title = "heatmap-stripes-climate · python · letsplot · anyplot.ai"
ratio = 67 / len(title) if len(title) > 67 else 1.0
title_fontsize = max(11, round(16 * ratio))

plot = (
    ggplot(df, aes(x=YEAR, y=BAND, fill=ANOMALY))
    + geom_tile(
        width=1.0, height=1.0, tooltips=layer_tooltips().line(f"Year: @{{{YEAR}}}").line(f"Anomaly: @{{{ANOMALY}}} °C")
    )
    + scale_fill_gradient2(low=COLD, mid=PAGE_BG, high=WARM, midpoint=0, limits=[-vmax, vmax], name="")
    + scale_x_continuous(expand=[0, 0])
    + scale_y_continuous(expand=[0, 0])
    + labs(title=title)
    + theme_void()
    + theme(
        plot_title=element_text(size=title_fontsize, color=INK),
        legend_position="none",
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_margin=[30, 0, 0, 0],
    )
    + ggsize(800, 450)
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
