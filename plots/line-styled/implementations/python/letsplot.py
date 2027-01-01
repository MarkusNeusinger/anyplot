"""anyplot.ai
line-styled: Styled Line Plot
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-22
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
    geom_line,
    ggplot,
    ggsave,
    ggsize,
    labs,
    scale_color_manual,
    scale_linetype_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: all eight positions, one per series in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: standard line styles in the order the spec lists them (solid, dashed, dotted, dash-dot)
LINE_STYLES = ["solid", "dashed", "dotted", "dotdash", "longdash", "twodash"]

# Columns: set these to your table's column names
DAY = "Day of June"  # role: x
CITIES = ["Paris", "Athens", "Seattle", "Delhi"]  # role: y_
TEMPERATURE = "Daily mean temperature (°C)"
CITY = "City"

# Data: replace this block with your own table, for example df = pd.read_csv("june_temperatures.csv")
rng = np.random.default_rng(7)
n_days = 30
june_means = [18.8, 26.6, 16.7, 33.3]
series = {}
for city, mean in zip(CITIES, june_means, strict=True):
    # Slowly mean-reverting weather: spells of several days, about 1 °C change from day to day
    anomaly = np.zeros(n_days)
    for day in range(1, n_days):
        anomaly[day] = 0.8 * anomaly[day - 1] + rng.normal(0, 1.45)
    anomaly = anomaly - anomaly.mean()
    anomaly = anomaly * min(1.0, 3.8 / np.abs(anomaly).max())
    series[city] = np.round(mean + anomaly, 1)
df = pd.DataFrame({DAY: np.arange(1, n_days + 1), **series})

# Plot
long_df = df.melt(id_vars=DAY, value_vars=CITIES, var_name=CITY, value_name=TEMPERATURE)
n_series = len(CITIES)
y_low = np.floor(long_df[TEMPERATURE].min() / 5) * 5
y_high = np.ceil(long_df[TEMPERATURE].max() / 5) * 5
title = "line-styled · python · letsplot · anyplot.ai"

anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    panel_grid_major=element_line(color=GRID, size=0.3),
    panel_grid_minor=element_blank(),
    axis_title=element_text(size=12, color=INK),
    axis_text=element_text(size=10, color=INK_SOFT),
    axis_line=element_line(color=INK_SOFT, size=0.5),
    plot_title=element_text(size=16, color=INK),
    legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
    legend_text=element_text(size=10, color=INK_SOFT),
    legend_title=element_text(size=10, color=INK),
    legend_position="right",
    legend_key_width=60,
)

plot = (
    ggplot(long_df, aes(x=DAY, y=TEMPERATURE, color=CITY, linetype=CITY))
    + geom_line(size=1.2)
    + scale_color_manual(values=IMPRINT_PALETTE[:n_series])
    + scale_linetype_manual(values=LINE_STYLES[:n_series])
    + scale_x_continuous(breaks=[1, *range(5, int(df[DAY].max()) + 1, 5)])
    + scale_y_continuous(breaks=list(np.arange(y_low, y_high + 1, 5)))
    + labs(title=title)
    + anyplot_theme
    + ggsize(800, 450)
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
