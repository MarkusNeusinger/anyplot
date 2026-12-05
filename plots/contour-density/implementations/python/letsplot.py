""" anyplot.ai
contour-density: Density Contour Plot
Library: letsplot 4.11.0 | Python 3.14.10
Quality: 82/100 | Updated: 2026-12-05
"""

import os

import numpy as np
import pandas as pd
from lets_plot import *


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
RULE = "rgba(26,26,23,0.10)" if THEME == "light" else "rgba(240,239,232,0.10)"
BRAND = "#009E73"

TEMPERATURE = "Temperature (°C)"  # role: x
HUMIDITY = "Relative Humidity (%)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("measurements.csv")
np.random.seed(42)
clusters = [(400, 22, 3, 55, 8), (300, 32, 5, 75, 10), (150, 15, 2, 80, 5)]  # n, x mean, x sd, y mean, y sd
draws = [(np.random.normal(mx, sx, n), np.random.normal(my, sy, n)) for n, mx, sx, my, sy in clusters]
x = np.concatenate([d[0] for d in draws])
y = np.concatenate([d[1] for d in draws])
df = pd.DataFrame({TEMPERATURE: x, HUMIDITY: y})

# Plot - density contour with scatter overlay for context
anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    panel_grid_major=element_line(color=RULE, size=0.3),
    panel_grid_minor=element_blank(),
    axis_title=element_text(size=12, color=INK),
    axis_text=element_text(size=10, color=INK_SOFT),
    plot_title=element_text(size=16, color=INK),
    axis_line=element_line(color=INK_SOFT, size=0.5),
)

plot = (
    ggplot(df, aes(x=TEMPERATURE, y=HUMIDITY))
    + geom_density2d(color=BRAND, size=0.8, bins=10)
    + geom_point(color=BRAND, alpha=0.2, size=1.3)
    + labs(title="contour-density · python · letsplot · anyplot.ai")
    + theme_minimal()
    + anyplot_theme
    + ggsize(800, 450)
)

# Save as PNG (scale 4x for 3200 × 1800 px) and HTML
ggsave(plot, f"plot-{THEME}.png", scale=4, path=".")
ggsave(plot, f"plot-{THEME}.html", path=".")
