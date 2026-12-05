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
    labs,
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

# Imprint palette: one position per component
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
PERIOD = 12  # months per seasonal cycle

# Columns: set these to your table's column names
DATE = "Date"  # role: date
TEMPERATURE = "Temperature (°C)"  # role: value
COMPONENT = "Component"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("temperature.csv")
rng = np.random.default_rng(42)
months = pd.date_range("2014-01-01", periods=120, freq="MS")
step = np.arange(len(months))
climate_trend = (
    13.5 + 0.1 * step / 12 + 0.15 * np.sin(2 * np.pi * step / 60)
)  # slow warming with a faint multi-year swell
annual_cycle = 10 * np.sin(2 * np.pi * (step - 3) / 12)  # peaks in July, bottoms out in January
noise = rng.normal(0, 1.1, len(months))
noise[[27, 71, 99]] += [3.5, -3.8, 3.2]  # a few anomalous months
df = pd.DataFrame({DATE: months, TEMPERATURE: climate_trend + annual_cycle + noise})

# Plot: additive decomposition, one panel per component on a shared date axis
series = df.set_index(DATE)[TEMPERATURE].interpolate(
    limit_direction="both"
)  # the decomposition needs a gap-free series
result = seasonal_decompose(series, model="additive", period=min(PERIOD, len(series) // 2))
names = ["Original", "Trend", "Seasonal", "Residual"]
parts = [series, result.trend, result.seasonal, result.resid]
# Facets sort their labels alphabetically, so a number keeps the panel order of the spec
long = pd.concat(
    [
        pd.DataFrame({DATE: df[DATE], TEMPERATURE: part.to_numpy(), COMPONENT: f"{i} · {name}"})
        for i, (name, part) in enumerate(zip(names, parts, strict=True), start=1)
    ]
).dropna()
colors = {c: IMPRINT_PALETTE[i] for i, c in enumerate(long[COMPONENT].unique())}

title = "timeseries-decomposition · python · letsplot · anyplot.ai"

plot = (
    ggplot(long, aes(x=DATE, y=TEMPERATURE, color=COMPONENT))
    + geom_line(size=1.0, show_legend=False)
    + facet_grid(y=COMPONENT, scales="free_y")
    + scale_color_manual(values=list(colors.values()))
    + scale_x_datetime(format="%Y")
    + labs(x=DATE, y=TEMPERATURE)
    + ggtitle(title)
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid_major=element_line(color=GRID, size=0.3),
        panel_grid_minor=element_blank(),
        axis_title=element_text(color=INK, size=13),
        axis_text=element_text(color=INK_SOFT, size=11),
        axis_line=element_blank(),
        axis_ticks=element_line(color=INK_SOFT),
        plot_title=element_text(color=INK, size=16, face="bold"),
        strip_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        strip_text=element_text(color=INK, size=12, face="bold"),
    )
    + ggsize(800, 450)
)

# Save PNG and HTML
ggsave(plot, f"plot-{THEME}.png", scale=4)
ggsave(plot, f"plot-{THEME}.html")

# Move files from lets-plot subdirectory to current directory if needed
lp_dir = "lets-plot-images"
if os.path.exists(lp_dir):
    for fname in [f"plot-{THEME}.png", f"plot-{THEME}.html"]:
        src = os.path.join(lp_dir, fname)
        if os.path.exists(src):
            shutil.move(src, fname)
    if not os.listdir(lp_dir):
        os.rmdir(lp_dir)
