""" anyplot.ai
gain-curve: Cumulative Gains Chart
Library: letsplot 4.11.0 | Python 3.14.10
Quality: 82/100 | Updated: 2026-12-03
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
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: all eight positions, in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
Y_TRUE = "y_true"  # role: y_true
Y_SCORE = "y_score"  # role: y_score

# Data: replace this block with your own table, for example df = pd.read_csv("scores.csv")
np.random.seed(42)
n_samples = 1000
customer_score = np.random.beta(2, 5, n_samples)
actual = (np.random.random(n_samples) < customer_score * 0.6 + 0.05).astype(int)
score = np.clip(customer_score + np.random.normal(0, 0.1, n_samples), 0, 1)
df = pd.DataFrame({Y_TRUE: actual, Y_SCORE: score})

# Plot: reads only df and the constants above
ranked = df.sort_values(Y_SCORE, ascending=False)[Y_TRUE].to_numpy()
n_rows = len(ranked)
total_positives = ranked.sum()
population_pct = np.arange(0, n_rows + 1) / n_rows * 100
gains = np.insert(np.cumsum(ranked), 0, 0) / total_positives * 100
perfect_gains = np.minimum(population_pct / (total_positives / n_rows * 100), 1) * 100

curves = pd.concat(
    [
        pd.DataFrame({"Population": population_pct, "Gain": gains, "Curve": "Model"}),
        pd.DataFrame({"Population": population_pct, "Gain": perfect_gains, "Curve": "Perfect model"}),
        pd.DataFrame({"Population": population_pct, "Gain": population_pct, "Curve": "Random selection"}),
    ],
    ignore_index=True,
)
colors = {"Model": IMPRINT_PALETTE[0], "Perfect model": IMPRINT_PALETTE[2], "Random selection": INK_SOFT}

plot = (
    ggplot(curves, aes(x="Population", y="Gain", color="Curve"))
    + geom_line(size=1.2)
    + scale_color_manual(values=colors)
    + scale_x_continuous(limits=[0, 100], expand=[0, 0])
    + scale_y_continuous(limits=[0, 100], expand=[0, 0])
    + labs(
        x="Population Targeted (%)",
        y="Positive Cases Captured (%)",
        title="gain-curve · python · letsplot · anyplot.ai",
    )
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid_major=element_line(color=GRID, size=0.3),
        panel_grid_minor=element_blank(),
        axis_title=element_text(size=12, color=INK),
        axis_text=element_text(size=10, color=INK_SOFT),
        axis_line=element_line(color=INK_SOFT),
        plot_title=element_text(size=16, color=INK),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_title=element_text(size=12, color=INK),
        legend_position=[0.85, 0.25],
        plot_margin=[10, 24, 8, 8],
    )
    + ggsize(800, 450)
)

# Save
ggsave(plot, os.path.join(os.getcwd(), f"plot-{THEME}.png"), scale=4)
ggsave(plot, os.path.join(os.getcwd(), f"plot-{THEME}.html"))
