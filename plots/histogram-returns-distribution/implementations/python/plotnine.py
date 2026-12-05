"""anyplot.ai
histogram-returns-distribution: Returns Distribution Histogram
Library: plotnine 0.15.4 | Python 3.13.13
Quality: pending | Updated: 2026-05-20
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    annotate,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_histogram,
    geom_line,
    geom_vline,
    ggplot,
    labs,
    scale_color_manual,
    scale_fill_manual,
    scale_linetype_manual,
    theme,
    theme_minimal,
)
from scipy import stats


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
N_BINS = 30  # bins across the observed range
TAIL_SIGMA = 2  # tail regions start this many standard deviations from the mean
REGIONS = ["Left Tail", "Center", "Right Tail"]
LINE_FIT, LINE_MEAN, LINE_SIGMA = "Normal fit", "Mean", "±2σ"

# Columns: set these to your table's column names
DATE = "Date"  # role: date
RETURNS = "Daily returns (%)"  # role: returns
REGION = "Region"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("returns.csv")
# One trading year of daily returns: a mixture of normals gives slightly fat tails
np.random.seed(42)
n_days = 252
normal_returns = np.random.normal(0.0005, 0.015, int(n_days * 0.9))
fat_tail_returns = np.random.normal(0, 0.04, int(n_days * 0.1))
sample = np.concatenate([normal_returns, fat_tail_returns])
np.random.shuffle(sample)
df = pd.DataFrame({DATE: pd.bdate_range("2024-01-02", periods=len(sample)), RETURNS: sample * 100})

# Plot
returns = df[RETURNS]
mean_ret = returns.mean()
std_ret = returns.std(ddof=0)
lower_tail = mean_ret - TAIL_SIGMA * std_ret
upper_tail = mean_ret + TAIL_SIGMA * std_ret
df[REGION] = pd.cut(returns, bins=[-np.inf, lower_tail, upper_tail, np.inf], labels=REGIONS)

# One bin width feeds both the histogram and the scaling of the fitted curve onto the count axis
bin_width = (returns.max() - returns.min()) / N_BINS
x_range = np.linspace(returns.min() - 1, returns.max() + 1, 300)
df_fit = pd.DataFrame(
    {"x": x_range, "y": stats.norm.pdf(x_range, mean_ret, std_ret) * len(returns) * bin_width, "line": LINE_FIT}
)
df_refs = pd.DataFrame({"x": [mean_ret, lower_tail, upper_tail], "line": [LINE_MEAN, LINE_SIGMA, LINE_SIGMA]})
line_order = [LINE_FIT, LINE_MEAN, LINE_SIGMA]

stats_label = (
    f"Mean: {mean_ret:.2f}%\nStd Dev: {std_ret:.2f}%\n"
    f"Skewness: {stats.skew(returns):.2f}\nExc. Kurtosis: {stats.kurtosis(returns):.2f}"
)

plot = (
    ggplot(df, aes(x=RETURNS, fill=REGION))
    + geom_histogram(binwidth=bin_width, color=PAGE_BG, alpha=0.85, size=0.3)
    + geom_line(df_fit, aes(x="x", y="y", color="line", linetype="line"), size=1.2, inherit_aes=False)
    + geom_vline(
        df_refs, aes(xintercept="x", color="line", linetype="line"), size=0.8, inherit_aes=False, show_legend=False
    )
    + scale_fill_manual(
        values={"Left Tail": IMPRINT_PALETTE[1], "Center": IMPRINT_PALETTE[0], "Right Tail": IMPRINT_PALETTE[1]},
        limits=REGIONS,
    )
    + scale_color_manual(
        values={LINE_FIT: IMPRINT_PALETTE[2], LINE_MEAN: INK, LINE_SIGMA: IMPRINT_PALETTE[1]},
        limits=line_order,
        name="Reference",
    )
    + scale_linetype_manual(
        values={LINE_FIT: "solid", LINE_MEAN: "dashed", LINE_SIGMA: "dotted"}, limits=line_order, name="Reference"
    )
    + annotate(
        "label",
        x=returns.max() - 0.5,
        y=df_fit["y"].max() * 0.92,
        label=stats_label,
        ha="right",
        va="top",
        size=9,
        fill=ELEVATED_BG,
        color=INK,
        label_size=0.3,
        label_padding=0.4,
    )
    + labs(x=RETURNS, y="Frequency", title="histogram-returns-distribution · python · plotnine · anyplot.ai")
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        panel_border=element_blank(),
        axis_line=element_line(color=INK_SOFT),
        panel_grid_major=element_line(color=INK_SOFT, size=0.3, alpha=0.10),
        panel_grid_minor=element_blank(),
        plot_title=element_text(color=INK, size=12),
        axis_title=element_text(color=INK, size=10),
        axis_text=element_text(color=INK_SOFT, size=8),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        legend_text=element_text(color=INK_SOFT, size=8),
        legend_title=element_text(color=INK, size=8),
        legend_position="right",
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
