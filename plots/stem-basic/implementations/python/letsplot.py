""" anyplot.ai
stem-basic: Basic Stem Plot
Library: letsplot 4.11.0 | Python 3.14.10
Quality: 83/100 | Updated: 2026-12-02
"""
# ruff: noqa: F405

import os

import numpy as np
import pandas as pd
from lets_plot import *  # noqa: F403


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
RULE = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette - first series is always #009E73
BRAND = "#009E73"

# Columns: set these to your table's column names
SAMPLE = "Sample Index"  # role: x
AMPLITUDE = "Amplitude (a.u.)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("signal.csv")
# Discrete samples of a damped oscillation (impulse response)
np.random.seed(42)
n = 30
index = np.arange(n)
signal = np.exp(-index / 10) * np.cos(index * 0.8) + np.random.randn(n) * 0.05
df = pd.DataFrame({SAMPLE: index, AMPLITUDE: signal})

# Plot
plot = (
    ggplot(df, aes(x=SAMPLE))
    + geom_hline(yintercept=0, color=INK_SOFT, size=0.5)
    + geom_segment(aes(xend=SAMPLE, yend=AMPLITUDE), y=0, color=BRAND, size=1.2)
    + geom_point(
        aes(y=AMPLITUDE),
        color=BRAND,
        fill=BRAND,
        size=3.5,
        stroke=1.2,
        shape=21,
        tooltips=layer_tooltips().title(f"{SAMPLE} @{{{SAMPLE}}}").line(f"{AMPLITUDE}|@{{{AMPLITUDE}}}"),
    )
    + labs(title="stem-basic · python · letsplot · anyplot.ai")
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_border=element_blank(),
        panel_grid_major=element_line(color=RULE, size=0.3),
        panel_grid_minor=element_blank(),
        axis_title=element_text(size=12, color=INK),
        axis_text=element_text(size=10, color=INK_SOFT),
        axis_ticks=element_line(color=INK_SOFT),
        axis_line_x=element_line(color=INK_SOFT, size=0.4),
        axis_line_y=element_line(color=INK_SOFT, size=0.4),
        plot_title=element_text(size=16, color=INK),
    )
    + ggsize(800, 450)
)

# Save PNG (scale 4x for 3200 x 1800 px) and the interactive HTML
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
