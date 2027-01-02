""" anyplot.ai
calibration-curve: Calibration Curve
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 87/100 | Updated: 2027-01-02
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    coord_fixed,
    element_line,
    element_rect,
    element_text,
    geom_abline,
    geom_line,
    geom_point,
    geom_text,
    ggplot,
    guide_legend,
    guides,
    labs,
    scale_size_area,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BRAND = "#009E73"  # Imprint palette position 1 — a single model uses it alone

# Constants
N_BINS = 10  # equal-width probability bins, as the spec asks

# Columns: set these to your table's column names
Y_TRUE = "Rained next day"  # role: y_true
Y_PROB = ["Forecast probability of rain"]  # role: y_prob

# Data: replace this block with your own table, for example df = pd.read_csv("predictions.csv")
np.random.seed(42)
n_samples = 2000
# 2,000 next-day rain forecasts that promise somewhat more rain than falls
prob = np.random.beta(1.2, 1.6, n_samples)
true_prob = np.clip(0.9 * prob - 0.03 + np.random.normal(0, 0.04, n_samples), 0, 1)
df = pd.DataFrame({Y_TRUE: (np.random.random(n_samples) < true_prob).astype(int), Y_PROB[0]: prob})

# Plot: reads only df and the constants above
bin_index = np.clip(np.digitize(df[Y_PROB[0]], np.linspace(0, 1, N_BINS + 1)) - 1, 0, N_BINS - 1)
bins = (
    df.groupby(bin_index)
    .agg(mean_predicted=(Y_PROB[0], "mean"), fraction_positives=(Y_TRUE, "mean"), count=(Y_TRUE, "size"))
    .reset_index(drop=True)
)
size_breaks = [50, 150, 250]  # size-key entries, in days per bin
size_max = max(bins["count"].max(), size_breaks[-1])

# Expected Calibration Error: count-weighted gap between observed and predicted
ece = (bins["count"] * (bins["fraction_positives"] - bins["mean_predicted"]).abs()).sum() / bins["count"].sum()

anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_grid_major=element_line(color=INK, size=0.3, alpha=0.10),
    panel_grid_minor=element_line(color=INK, size=0.2, alpha=0.05),
    axis_title=element_text(size=11, color=INK),
    axis_text=element_text(size=9, color=INK_SOFT),
    axis_line=element_line(color=INK_SOFT, size=0.8),
    plot_title=element_text(size=12, color=INK),
    plot_subtitle=element_text(size=10, color=INK_SOFT),
    legend_background=element_rect(fill="none", color="none"),
    legend_key=element_rect(fill="none", color="none"),
    legend_text=element_text(color=INK_SOFT),
    legend_title=element_text(color=INK),
)

plot = (
    ggplot(bins, aes(x="mean_predicted", y="fraction_positives"))
    + geom_abline(intercept=0, slope=1, linetype="dashed", color=INK_SOFT, size=0.8)
    + geom_line(color=BRAND, size=1.0)
    + geom_text(
        x=0.5,
        y=0.5,
        label="Perfect calibration",
        angle=45,
        ha="center",
        va="bottom",
        nudge_y=0.02,
        size=9,
        color=INK_SOFT,
    )
    + geom_point(aes(size="count"), color=BRAND, fill=BRAND, stroke=0, alpha=0.85)
    + scale_size_area(max_size=8, limits=(0, size_max), breaks=size_breaks, name="Forecast days per bin")
    + guides(size=guide_legend(override_aes={"alpha": 0.85}))
    + labs(
        x="Mean forecast probability of rain",
        y="Observed fraction of rainy days",
        title="calibration-curve · python · plotnine · anyplot.ai",
        subtitle=f"Next-day rain forecast · ECE = {ece:.3f}",
    )
    + coord_fixed(ratio=1, xlim=(0, 1), ylim=(0, 1))
    + theme_minimal()
    + anyplot_theme
    + theme(figure_size=(6, 6), legend_position=(0.97, 0.04), legend_justification=(1, 0))
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in", verbose=False)
