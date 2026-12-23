""" anyplot.ai
bar-line-dual-axis: Combo Chart with Bars and a Line on Two Y Axes
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 85/100 | Created: 2026-12-23
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import MaxNLocator


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: position 1 for the columns, position 2 for the line
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
MONTH = "Month (2025)"  # role: period
OVERNIGHT_STAYS = "Hotel overnight stays (thousand)"  # role: bar_value
DAILY_RATE = "Average daily room rate (EUR)"  # role: line_value

# Data: replace this block with your own table, for example df = pd.read_csv("hotel_stats.csv")
df = pd.DataFrame(
    {
        MONTH: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
        OVERNIGHT_STAYS: [182, 196, 241, 298, 356, 412, 468, 487, 379, 305, 214, 236],
        DAILY_RATE: [96.4, 98.1, 104.7, 112.3, 121.8, 134.6, 142.9, 139.5, 127.2, 115.4, 101.6, 118.9],
    }
)

# Plot: reads only df and the constants above
x = np.arange(len(df))
stays = df[OVERNIGHT_STAYS].astype(float)
rates = df[DAILY_RATE].astype(float)
bar_color = IMPRINT_PALETTE[0]
line_color = IMPRINT_PALETTE[1]

fig, ax_bars = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax_bars.set_facecolor(PAGE_BG)
ax_line = ax_bars.twinx()

bars = ax_bars.bar(
    x, stays, width=0.62, color=bar_color, edgecolor=PAGE_BG, linewidth=0.8, label=OVERNIGHT_STAYS, zorder=2
)
(line,) = ax_line.plot(
    x,
    rates,
    color=line_color,
    linewidth=2.8,
    marker="o",
    markersize=7,
    markerfacecolor=line_color,
    markeredgecolor=PAGE_BG,
    markeredgewidth=1.2,
    label=DAILY_RATE,
    zorder=3,
)

# Axes ranges: columns from zero, the line from its own data
ax_bars.set_ylim(0, stays.max() * 1.15)
rate_min, rate_max = rates.min(), rates.max()
rate_pad = (rate_max - rate_min) * 0.12
ax_line.set_ylim(rate_min - rate_pad, rate_max + rate_pad)
ax_line.yaxis.set_major_locator(MaxNLocator(nbins=6))

# Style
title = "Hotel Stays vs Room Rate · bar-line-dual-axis · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12
ax_bars.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK, pad=28)

ax_bars.set_xticks(x, df[MONTH])
ax_bars.set_xlim(-0.6, len(df) - 0.4)
ax_bars.set_xlabel(MONTH, fontsize=10, color=INK)
ax_bars.set_ylabel(OVERNIGHT_STAYS, fontsize=10, color=bar_color, fontweight="medium")
ax_line.set_ylabel(DAILY_RATE, fontsize=10, color=line_color, fontweight="medium", rotation=270, labelpad=16)

ax_bars.tick_params(axis="x", labelsize=8, colors=INK_SOFT, length=0)
ax_bars.tick_params(axis="y", labelsize=8, colors=bar_color, labelcolor=INK_SOFT, length=4, width=1.2)
ax_line.tick_params(axis="y", labelsize=8, colors=line_color, labelcolor=INK_SOFT, length=4, width=1.2)

for spine_ax in (ax_bars, ax_line):
    spine_ax.spines["top"].set_visible(False)
ax_bars.spines["right"].set_visible(False)
ax_bars.spines["left"].set_color(bar_color)
ax_bars.spines["left"].set_linewidth(1.4)
ax_bars.spines["bottom"].set_color(INK_SOFT)
ax_line.spines["left"].set_visible(False)
ax_line.spines["bottom"].set_visible(False)
ax_line.spines["right"].set_color(line_color)
ax_line.spines["right"].set_linewidth(1.4)

# Gridlines from the column axis only
ax_bars.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK, zorder=0)
ax_bars.set_axisbelow(True)

leg = ax_bars.legend(
    handles=[bars, line],
    loc="lower center",
    bbox_to_anchor=(0.5, 1.0),
    ncol=2,
    fontsize=8,
    frameon=False,
    handlelength=2.2,
    columnspacing=2.5,
)
plt.setp(leg.get_texts(), color=INK_SOFT)

fig.subplots_adjust(left=0.09, right=0.91, top=0.86, bottom=0.12)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
