""" anyplot.ai
density-normal-shaded: Normal Distribution Curve with Shaded Probability Region
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 90/100 | Created: 2026-12-23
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
    geom_area,
    geom_line,
    geom_vline,
    ggplot,
    labs,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)
from scipy.stats import norm


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: the curve takes brand green, the tail beyond capacity matte red (shortfall = bad)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]
SHORTFALL = IMPRINT_PALETTE[4]

# Constants: the distribution and the cut-off, as the spec asks
MEAN = 46.0  # mean daily peak demand (GW)
SD = 4.0  # standard deviation of the daily peak (GW)
CUTOFF = 54.0  # firm generating capacity (GW): a peak above it needs imports or reserves

# Columns: set these to your table's column names
DEMAND = "Daily peak electricity demand (GW)"  # role: x
DENSITY = "Probability density (1/GW)"  # role: density

# Data: replace this block with your own table, for example df = pd.read_csv("normal_curve.csv")
grid = np.union1d(np.linspace(MEAN - 4 * SD, MEAN + 4 * SD, 400), [CUTOFF])
df = pd.DataFrame({DEMAND: grid, DENSITY: norm.pdf(grid, loc=MEAN, scale=SD)})

# Plot: reads only df and the constants above
tail = df[df[DEMAND] >= CUTOFF]
tail_share = norm.sf(CUTOFF, loc=MEAN, scale=SD)
peak = df[DENSITY].max()
x_min, x_max = df[DEMAND].min(), df[DEMAND].max()

# Standard deviation steps on the x axis, plus the cut-off
steps = np.arange(-4, 5)
breaks = sorted({*(MEAN + steps * SD).tolist(), CUTOFF})
labels = []
for b in breaks:
    k = (b - MEAN) / SD
    labels.append(f"{b:g}\n{'μ' if k == 0 else f'{k:+.0f}σ'}" if float(k).is_integer() else f"{b:g}")

label_x = CUTOFF + 0.53 * (x_max - CUTOFF)
label_y = norm.pdf(CUTOFF, loc=MEAN, scale=SD) + 0.28 * peak
arrow_x = CUTOFF + 0.15 * (x_max - CUTOFF)
probability_text = (
    f"P(peak > {CUTOFF:g} GW) = {tail_share:.4f}\n≈ {tail_share * 365:.0f} days a year\nabove firm capacity"
)

title = "Grid Peak Load vs Capacity · density-normal-shaded · python · plotnine · anyplot.ai"
title_size = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12

plot = (
    ggplot(df, aes(x=DEMAND, y=DENSITY))
    + geom_area(fill=BRAND, alpha=0.14)
    + geom_area(data=tail, fill=SHORTFALL, alpha=0.85)
    + geom_line(color=BRAND, size=1.4)
    + geom_vline(xintercept=CUTOFF, color=INK_SOFT, size=0.6, linetype="dashed")
    + annotate(
        "segment",
        x=label_x,
        xend=arrow_x,
        y=label_y - 0.02 * peak,
        yend=norm.pdf(arrow_x, loc=MEAN, scale=SD) * 0.5,
        color=INK_SOFT,
        size=0.5,
    )
    + annotate("text", x=label_x, y=label_y, label=probability_text, color=INK, size=8.5, ha="center", va="bottom")
    + annotate(
        "text",
        x=CUTOFF,
        y=peak * 1.04,
        label=f"Firm capacity {CUTOFF:g} GW",
        color=INK_SOFT,
        size=8,
        ha="left",
        nudge_x=0.012 * (x_max - x_min),
    )
    + scale_x_continuous(breaks=breaks, labels=labels, limits=(x_min, x_max), expand=(0.01, 0))
    + scale_y_continuous(limits=(0, peak * 1.1), expand=(0, 0))
    + labs(title=title)
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_grid_major_y=element_line(color=INK, size=0.3, alpha=0.15),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        axis_line=element_line(color=INK_SOFT, size=0.5),
        axis_ticks=element_blank(),
        axis_title=element_text(color=INK, size=10),
        axis_text=element_text(color=INK_SOFT, size=8),
        plot_title=element_text(color=INK, size=title_size, weight="bold"),
        text=element_text(color=INK),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
