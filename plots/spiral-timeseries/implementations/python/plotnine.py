"""anyplot.ai
spiral-timeseries: Spiral Time Series Chart
Library: plotnine 0.15.8 | Python 3.13.15
Quality: pending | Updated: 2026-08-18
"""

import os
import sys


# Prevent this file from shadowing the plotnine package when imported by name
_this_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if p not in ("", ".", _this_dir) and os.path.abspath(p) != _this_dir]
if "plotnine" in sys.modules and getattr(sys.modules["plotnine"], "__file__", "") == os.path.abspath(__file__):
    del sys.modules["plotnine"]

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    coord_fixed,
    element_blank,
    element_rect,
    element_text,
    geom_path,
    geom_segment,
    geom_text,
    ggplot,
    labs,
    scale_color_gradient2,
    theme,
    theme_minimal,
)


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
# Imprint diverging ramp for marks: red (hot) <-> grey midpoint that keeps contrast <-> blue (cold)
HOT, COLD = IMPRINT_PALETTE[4], IMPRINT_PALETTE[2]
DIV_MID_MARKS = "#6B6A63" if THEME == "light" else "#686762"

# Constants
R_BASE = 1.8  # radius of the first day
R_EXPAND = 1.3  # radius increase per full revolution
MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# Column constants
DATE = "Date"  # role: date
TEMP = "Temp (°C)"  # role: value
CYCLE = "Cycle period"  # role: cycle_period
X, Y, XEND, YEND, LABEL = "x", "y", "xend", "yend", "label"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("temperatures.csv")
np.random.seed(42)
dates = pd.date_range("2019-01-01", "2023-12-31", freq="D")
doy = dates.day_of_year.to_numpy()
# Daily temperature with Northern Hemisphere seasonal pattern (°C): peak late July, trough late January
temperature = (
    12.0
    + 13.0 * np.sin(2 * np.pi * (doy - 80) / 365)
    + 0.5 * (dates.year.to_numpy() - 2019)
    + np.random.normal(0, 2.0, len(dates))
)
df = pd.DataFrame({DATE: dates, TEMP: temperature, CYCLE: "year"})

# Plot
# Archimedean spiral: clockwise from top (Jan 1 = 12 o'clock), earliest data at the center
first_year = df[DATE].dt.year.min()
cycles = df[DATE].dt.year - first_year
days_in_year = np.where(df[DATE].dt.is_leap_year, 366, 365)
phase = (df[DATE].dt.day_of_year - 1) / days_in_year
elapsed = cycles + phase
theta = np.pi / 2 - 2 * np.pi * phase
r = R_BASE + R_EXPAND * elapsed
spiral = pd.DataFrame({X: r * np.cos(theta), Y: r * np.sin(theta), TEMP: df[TEMP]})
n_cycles = cycles.max() + 1

# Radial grid lines at month boundaries (non-leap reference year)
month_phase = (pd.date_range("2019-01-01", periods=12, freq="MS").day_of_year - 1) / 365
month_angles = np.pi / 2 - 2 * np.pi * month_phase.to_numpy()
r_inner = R_BASE * 0.55
r_outer = R_BASE + R_EXPAND * n_cycles + 0.2
grid = pd.DataFrame(
    {
        X: r_inner * np.cos(month_angles),
        Y: r_inner * np.sin(month_angles),
        XEND: r_outer * np.cos(month_angles),
        YEND: r_outer * np.sin(month_angles),
    }
)

# Month labels just beyond the outer spiral edge
r_label = r_outer + 0.6
month_labels = pd.DataFrame({X: r_label * np.cos(month_angles), Y: r_label * np.sin(month_angles), LABEL: MONTH_NAMES})

# Year labels at the start of each revolution, nudged radially inward into the gap between
# rings (the curve is nearly tangential at the Jan line) and left of the Jan grid line
year_labels = pd.DataFrame(
    {
        X: -0.45,
        Y: R_BASE + R_EXPAND * np.arange(n_cycles) - 0.55 * R_EXPAND,
        LABEL: [str(first_year + k) for k in range(n_cycles)],
    }
)

# Symmetric plot bounds so the spiral sits centered
extent = r_label + 0.7

plot = (
    ggplot(spiral, aes(X, Y, color=TEMP))
    + geom_segment(
        data=grid, mapping=aes(x=X, y=Y, xend=XEND, yend=YEND), color=INK_SOFT, size=0.4, alpha=0.35, inherit_aes=False
    )
    + geom_path(size=1.3)
    + geom_text(data=month_labels, mapping=aes(x=X, y=Y, label=LABEL), color=INK_SOFT, size=3.8, inherit_aes=False)
    + geom_text(
        data=year_labels, mapping=aes(x=X, y=Y, label=LABEL), color=INK_MUTED, size=3.4, ha="right", inherit_aes=False
    )
    + scale_color_gradient2(low=COLD, mid=DIV_MID_MARKS, high=HOT, midpoint=float(df[TEMP].mean()), name=TEMP)
    + coord_fixed(ratio=1, xlim=(-extent, extent), ylim=(-extent, extent))
    + labs(title="spiral-timeseries · python · plotnine · anyplot.ai")
    + theme_minimal()
    + theme(
        figure_size=(6, 6),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        panel_grid_major=element_blank(),
        panel_grid_minor=element_blank(),
        panel_border=element_blank(),
        axis_title=element_blank(),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        axis_line=element_blank(),
        plot_title=element_text(color=INK, size=13),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT, size=0.3),
        legend_text=element_text(color=INK_SOFT, size=8),
        legend_title=element_text(color=INK, size=9),
        legend_position="right",
        legend_box_margin=9,
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6)
