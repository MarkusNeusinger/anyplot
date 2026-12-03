"""anyplot.ai
timeseries-decomposition: Time Series Decomposition Plot
Library: letsplot 4.9.0 | Python 3.13.13
Quality: pending | Updated: 2026-05-14
"""

import os
import shutil

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    facet_grid,
    geom_line,
    ggplot,
    ggsave,
    ggsize,
    ggtitle,
    scale_color_manual,
    scale_x_datetime,
    theme,
)
from statsmodels.tsa.seasonal import seasonal_decompose


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette, positions 1-4: one color per component
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233"]

# Constants
PERIOD = 12  # months per seasonal cycle
N_MONTHS = 120
TITLE = "timeseries-decomposition · python · letsplot · anyplot.ai"

# Columns
DATE = "Date"  # role: date
VALUE = "°C"  # role: value
COMPONENT = "Component"  # facet label, added by the decomposition

# Data: monthly mean temperature, ten years, decomposed additively
rng = np.random.default_rng(42)
dates = pd.date_range("2014-01-01", periods=N_MONTHS, freq="MS")
months = np.arange(N_MONTHS)
series = pd.Series(
    15 + 0.01 * months + 10 * np.sin(2 * np.pi * months / PERIOD) + rng.normal(0, 1.5, N_MONTHS), index=dates
)
parts = seasonal_decompose(series, model="additive", period=PERIOD)
df = pd.concat(
    [
        pd.DataFrame({DATE: dates, VALUE: part.to_numpy(), COMPONENT: name})
        for name, part in [
            ("Original", series),
            ("Trend", parts.trend),
            ("Seasonal", parts.seasonal),
            ("Residual", parts.resid),
        ]
    ]
).dropna()
df[COMPONENT] = pd.Categorical(df[COMPONENT], categories=list(df[COMPONENT].unique()), ordered=True)

# Plot
anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    panel_grid_major=element_line(color=GRID, size=0.3),
    panel_grid_minor=element_blank(),
    axis_title=element_text(color=INK, size=12),
    axis_text=element_text(color=INK_SOFT, size=10),
    axis_line=element_line(color=INK_SOFT),
    plot_title=element_text(color=INK, size=16, face="bold"),
    strip_text=element_text(color=INK, size=13, face="bold", hjust=0),
    strip_background=element_blank(),
    legend_position="none",
)

plot = (
    ggplot(df, aes(x=DATE, y=VALUE, color=COMPONENT))
    + geom_line(size=1.0)
    + facet_grid(y=COMPONENT, scales="free_y", y_order=0)
    + scale_color_manual(values=IMPRINT_PALETTE)
    + scale_x_datetime(limits=[df[DATE].min(), df[DATE].max()], format="%Y")
    + ggtitle(TITLE)
    + anyplot_theme
    + ggsize(800, 450)
)

# Save
ggsave(plot, f"plot-{THEME}.png", scale=4)
ggsave(plot, f"plot-{THEME}.html")

# lets-plot writes into a subdirectory; move the files next to the script
lp_dir = "lets-plot-images"
if os.path.exists(lp_dir):
    for fname in [f"plot-{THEME}.png", f"plot-{THEME}.html"]:
        src = os.path.join(lp_dir, fname)
        if os.path.exists(src):
            shutil.move(src, fname)
    if not os.listdir(lp_dir):
        os.rmdir(lp_dir)
