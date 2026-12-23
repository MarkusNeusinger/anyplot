""" anyplot.ai
bar-line-dual-axis: Combo Chart with Bars and a Line on Two Y Axes
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 85/100 | Created: 2026-12-23
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — canonical order, first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BAR_COLOR = IMPRINT_PALETTE[0]
LINE_COLOR = IMPRINT_PALETTE[1]

sns.set_theme(
    style="ticks",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.edgecolor": INK_SOFT,
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": INK_SOFT,
        "ytick.color": INK_SOFT,
        "grid.color": INK,
        "grid.alpha": 0.15,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Columns: set these to your table's column names
MONTH = "Month (2025)"  # role: period
RAINFALL = "Monthly rainfall (mm)"  # role: bar_value
SEA_TEMP = "Mean sea surface temperature (°C)"  # role: line_value

# Data: replace this block with your own table, for example df = pd.read_csv("buoy_station.csv")
df = pd.DataFrame(
    {
        MONTH: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
        RAINFALL: [128, 96, 88, 64, 58, 52, 47, 66, 91, 132, 149, 141],
        SEA_TEMP: [9.8, 9.1, 9.0, 9.7, 11.4, 13.6, 15.8, 16.9, 16.2, 14.3, 12.4, 10.9],
    }
)

# Plot: reads only df and the constants above
positions = np.arange(len(df))
bar_top = df[RAINFALL].max()
line_low, line_high = df[SEA_TEMP].min(), df[SEA_TEMP].max()
line_pad = max(line_high - line_low, abs(line_high) * 0.05, 1e-9) * 0.15

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)
sns.barplot(
    data=df, x=MONTH, y=RAINFALL, color=BAR_COLOR, edgecolor=PAGE_BG, linewidth=0.8, width=0.7, saturation=1, ax=ax
)

# Line on its own right axis, one marker at the center of each column
ax_line = ax.twinx()
sns.lineplot(
    x=positions,
    y=df[SEA_TEMP].to_numpy(),
    color=LINE_COLOR,
    linewidth=2.8,
    marker="o",
    markersize=8,
    markeredgecolor=PAGE_BG,
    markeredgewidth=1.2,
    ax=ax_line,
)

# Style
title = "bar-line-dual-axis · python · seaborn · anyplot.ai"
ax.set_title(title, fontsize=round(12 * min(1.0, 67 / len(title))), fontweight="medium", color=INK, pad=10)
ax.set_xlabel(MONTH, fontsize=10, color=INK)
ax.set_ylabel(RAINFALL, fontsize=10, color=BAR_COLOR, fontweight="medium")
ax_line.set_ylabel(SEA_TEMP, fontsize=10, color=LINE_COLOR, fontweight="medium", rotation=270, labelpad=14)

ax.set_ylim(0, bar_top * 1.12)
ax.set_xlim(-0.6, len(df) - 0.4)
ax_line.set_ylim(line_low - line_pad, line_high + line_pad)

ax.tick_params(axis="x", labelsize=8, length=0)
ax.tick_params(axis="y", labelsize=8, length=4, width=1.4, color=BAR_COLOR)
ax_line.tick_params(axis="y", labelsize=8, length=4, width=1.4, color=LINE_COLOR)

# Gridlines belong to the rainfall axis only
ax.yaxis.grid(True, linewidth=0.8)
ax.set_axisbelow(True)
ax_line.grid(False)

ax.spines["top"].set_visible(False)
ax_line.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.spines["left"].set_color(BAR_COLOR)
ax.spines["left"].set_linewidth(1.4)
ax_line.spines["left"].set_visible(False)
ax_line.spines["bottom"].set_visible(False)
ax_line.spines["right"].set_color(LINE_COLOR)
ax_line.spines["right"].set_linewidth(1.4)

# Save
plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
