""" anyplot.ai
histogram-cumulative: Cumulative Histogram
Library: letsplot 4.11.0 | Python 3.14.10
Quality: 82/100 | Updated: 2026-12-03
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
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: first categorical position for the single series
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
N_BINS = 25

# Columns: set these to your table's column names
RESPONSE_TIME = "Response time (ms)"  # role: numeric
BIN_START = "Bin start (ms)"  # role: extra
BIN_END = "Bin end (ms)"  # role: extra
CUMULATIVE = "Cumulative count"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("response_times.csv")
np.random.seed(42)
response_times = np.concatenate(
    [
        np.random.exponential(scale=50, size=400),  # Normal requests
        np.random.exponential(scale=150, size=80),  # Slower requests
        np.random.uniform(300, 500, size=20),  # Occasional slow outliers
    ]
)
df = pd.DataFrame({RESPONSE_TIME: response_times})

# Plot
counts, bin_edges = np.histogram(df[RESPONSE_TIME].dropna(), bins=N_BINS)
bars = pd.DataFrame({BIN_START: bin_edges[:-1], BIN_END: bin_edges[1:], CUMULATIVE: np.cumsum(counts)})

plot = (
    ggplot(bars)
    + geom_rect(
        aes(xmin=BIN_START, xmax=BIN_END, ymax=CUMULATIVE), ymin=0, fill=IMPRINT_PALETTE[0], color=PAGE_BG, size=0.4
    )
    + labs(x=RESPONSE_TIME, y=CUMULATIVE, title="histogram-cumulative · python · letsplot · anyplot.ai")
    + scale_x_continuous(expand=[0.02, 0])
    + scale_y_continuous(expand=[0, 0, 0.05, 0])
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid_major=element_line(color=GRID, size=0.3),
        panel_grid_minor=element_blank(),
        axis_title=element_text(size=13, color=INK),
        axis_text=element_text(size=11, color=INK_SOFT),
        axis_line=element_line(color=INK_SOFT),
        plot_title=element_text(size=16, color=INK),
    )
    + ggsize(800, 450)
)

# Save with absolute paths
script_dir = os.path.dirname(os.path.abspath(__file__))
ggsave(plot, os.path.join(script_dir, f"plot-{THEME}.png"), scale=4)
ggsave(plot, os.path.join(script_dir, f"plot-{THEME}.html"))
