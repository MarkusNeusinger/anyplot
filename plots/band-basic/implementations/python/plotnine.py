"""anyplot.ai
band-basic: Basic Band Plot
Library: plotnine 0.15.4 | Python 3.13.13
Quality: pending | Updated: 2026-05-29
"""

import os
import sys


# Script is named plotnine.py — remove its directory from sys.path so the
# installed plotnine package is found instead of this file.
_this_dir = os.path.abspath(os.path.dirname(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or os.getcwd()) != _this_dir]

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_line,
    geom_ribbon,
    ggplot,
    labs,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)


# Theme-adaptive chrome tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — first series is always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
DAYS = "Time (days)"  # role: x
LOWER = "Lower bound (°C)"  # role: y_lower
UPPER = "Upper bound (°C)"  # role: y_upper
TEMPERATURE = "Temperature (°C)"  # role: y_center

# Data: replace this block with your own table, for example df = pd.read_csv("sensor.csv")
np.random.seed(42)
n_points = 60
days = np.linspace(0, 30, n_points)

# Central trend: temperature rising then stabilizing (realistic sensor pattern)
temperature = 18 + 4 * (1 - np.exp(-0.15 * days)) + 1.5 * np.sin(0.4 * days)
temperature = temperature + np.random.normal(0, 0.3, n_points)

# Uncertainty narrows as model calibrates, then widens for extrapolation
uncertainty = 1.8 * np.exp(-0.08 * days) + 0.3 + 0.04 * np.maximum(days - 20, 0)

df = pd.DataFrame(
    {
        DAYS: days,
        LOWER: temperature - 1.96 * uncertainty,
        UPPER: temperature + 1.96 * uncertainty,
        TEMPERATURE: temperature,
    }
)

# Plot
y_breaks = np.arange(np.ceil(df[LOWER].min() / 5) * 5, df[UPPER].max() + 1e-9, 5)
x_breaks = np.arange(0, df[DAYS].max() + 1e-9, 5)

plot = (
    ggplot(df, aes(x=DAYS))
    + geom_ribbon(aes(ymin=LOWER, ymax=UPPER), fill=IMPRINT_PALETTE[0], alpha=0.35)
    + geom_line(aes(y=TEMPERATURE), color=INK, size=1.0)
    + labs(
        x=DAYS,
        y=TEMPERATURE,
        title="Sensor Calibration Forecast · band-basic · python · plotnine · anyplot.ai",
        subtitle="Shaded region shows 95% confidence interval — narrowing during calibration, widening for extrapolation",
    )
    + scale_x_continuous(breaks=x_breaks)
    + scale_y_continuous(breaks=y_breaks, labels=lambda lst: [f"{v:.0f}°C" for v in lst])
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        text=element_text(size=7),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        plot_title=element_text(size=11, color=INK),
        plot_subtitle=element_text(size=8, color=INK_SOFT),
        panel_grid_major_y=element_line(color=INK, size=0.3, alpha=0.15),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        panel_border=element_blank(),
        axis_line=element_line(color=INK_SOFT, size=0.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
