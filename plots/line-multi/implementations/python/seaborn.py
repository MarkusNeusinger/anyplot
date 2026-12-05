""" anyplot.ai
line-multi: Multi-Line Comparison Plot
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 88/100 | Updated: 2026-12-05
"""

import calendar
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

# Imprint palette: all eight positions in canonical order (first series always #009E73)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Configure seaborn theme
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
MONTH = "Month"  # role: x
SALES = ["Sales (thousands USD)"]  # role: y
PRODUCT_LINE = "Product Line"  # role: series

# Data: replace this block with your own table, for example df = pd.read_csv("sales.csv")
np.random.seed(42)
months = np.arange(1, 13)

# Electronics: strong growth with a holiday boost
electronics = 50 + np.cumsum(np.random.randn(12) * 5 + 3)
electronics[10:] += 30

# Apparel: seasonal with summer and winter peaks
apparel = 40 + 15 * np.sin(np.linspace(0, 2 * np.pi, 12)) + np.random.randn(12) * 3

# Home & Garden: spring/summer peak
home_garden = 30 + 20 * np.sin(np.linspace(-np.pi / 2, 3 * np.pi / 2, 12)) + np.random.randn(12) * 4

# Sports: steady with slight seasonal variation
sports = 35 + 5 * np.sin(np.linspace(0, 2 * np.pi, 12) + np.pi / 4) + np.cumsum(np.random.randn(12) * 2)

# April: Home & Garden and Sports would otherwise sit ~2 units apart on a ~140-unit
# axis, hiding one marker behind the other, so the sample keeps them apart
home_garden[3] -= 6
sports[3] += 4

df = pd.DataFrame(
    {
        MONTH: np.tile(months, 4),
        SALES[0]: np.concatenate([electronics, apparel, home_garden, sports]),
        PRODUCT_LINE: ["Electronics"] * 12 + ["Apparel"] * 12 + ["Home & Garden"] * 12 + ["Sports"] * 12,
    }
)

# Plot: reads only df and the constants above; canvas fixed at figsize x dpi = 3200x1800px (16:9)
value = SALES[0]
lines = list(df[PRODUCT_LINE].unique())
palette = IMPRINT_PALETTE[: len(lines)]
last_month = df[MONTH].max()
final = df[df[MONTH] == last_month]
lead_row = final.loc[final[value].idxmax()]  # the line that ends highest
lead = df[df[PRODUCT_LINE] == lead_row[PRODUCT_LINE]].sort_values(MONTH)
lead_color = palette[lines.index(lead_row[PRODUCT_LINE])]

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Soft underlay glow behind the leading line to sharpen its hierarchy
ax.plot(lead[MONTH], lead[value], color=lead_color, linewidth=6, alpha=0.16, solid_capstyle="round", zorder=1)

sns.lineplot(
    data=df,
    x=MONTH,
    y=value,
    hue=PRODUCT_LINE,
    style=PRODUCT_LINE,
    markers=True,
    dashes=False,
    linewidth=2.5,
    markersize=8,
    markeredgecolor=PAGE_BG,
    markeredgewidth=1.3,
    errorbar=None,
    palette=palette,
    ax=ax,
    zorder=2,
)

# Callout on the line that ends highest, placed relative to the data ranges
x_span = df[MONTH].max() - df[MONTH].min()
y_span = df[value].max() - df[value].min()
ax.annotate(
    f"Holiday season lifts\n{lead_row[PRODUCT_LINE]} sharply",
    xy=(lead_row[MONTH], lead_row[value]),
    xytext=(lead_row[MONTH] - 0.214 * x_span, lead_row[value] + 0.108 * y_span),
    fontsize=8,
    color=INK_SOFT,
    ha="left",
    arrowprops={"arrowstyle": "-", "color": INK_SOFT, "linewidth": 1},
    bbox={"boxstyle": "round,pad=0.3", "facecolor": ELEVATED_BG, "edgecolor": INK_SOFT, "linewidth": 0.8},
)

# Styling
title = "line-multi · python · seaborn · anyplot.ai"
ax.set_title(title, fontsize=12, fontweight="medium", pad=14, color=INK)
ax.set_xlabel(MONTH, fontsize=10, color=INK)
ax.set_ylabel(value, fontsize=10, color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)

# Set x-ticks to month names
month_ticks = np.sort(df[MONTH].unique())
ax.set_xticks(month_ticks)
ax.set_xticklabels([calendar.month_abbr[int(m)] if 1 <= m <= 12 else f"{m:g}" for m in month_ticks], fontsize=8)

# Subtle grid
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8)
ax.xaxis.grid(False)

# Refined L-shaped frame
sns.despine(ax=ax, offset=6, trim=False)

# Legend styling — sns.move_legend repositions seaborn's auto-built hue+style legend
sns.move_legend(ax, loc="upper left", title=PRODUCT_LINE, title_fontsize=9, fontsize=8, framealpha=0.95)

fig.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
