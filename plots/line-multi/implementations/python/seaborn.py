"""anyplot.ai
line-multi: Multi-Line Comparison Plot
Library: seaborn 0.13.2 | Python 3.13.14
Quality: pending | Updated: 2026-08-05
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

# Imprint palette (first series always #009E73)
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

# Constants
MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# Columns: set these to your table's column names
MONTH = "Month"  # role: x
PRODUCTS = ["Electronics", "Apparel", "Home & Garden", "Sports"]  # role: y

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

# April: Home & Garden and Sports would otherwise sit ~2 units apart and hide one marker
home_garden[3] -= 6
sports[3] += 4

df = pd.DataFrame(
    {MONTH: months, PRODUCTS[0]: electronics, PRODUCTS[1]: apparel, PRODUCTS[2]: home_garden, PRODUCTS[3]: sports}
)

# Plot: reads only df and the constants above
SALES = "Sales (thousands USD)"
PRODUCT_LINE = "Product Line"
long_df = df.melt(id_vars=MONTH, value_vars=PRODUCTS, var_name=PRODUCT_LINE, value_name=SALES)


def month_name(m):
    """Month abbreviation for 1..12, else the raw value."""
    return MONTH_NAMES[int(m) - 1] if float(m).is_integer() and 1 <= m <= 12 else f"{m:g}"


# Canvas fixed at figsize x dpi = 3200x1800px (16:9), no bbox_inches='tight'
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Series in order of appearance; the lead series is the one holding the highest value
lines = list(long_df[PRODUCT_LINE].unique())
colors = dict(zip(lines, IMPRINT_PALETTE, strict=False))
peak = long_df.loc[long_df[SALES].idxmax()]
lead = peak[PRODUCT_LINE]
lead_rows = long_df[long_df[PRODUCT_LINE] == lead]

# Soft underlay glow behind the lead series to sharpen its hierarchy
ax.plot(
    lead_rows[MONTH], lead_rows[SALES], color=colors[lead], linewidth=6, alpha=0.16, solid_capstyle="round", zorder=1
)

sns.lineplot(
    data=long_df,
    x=MONTH,
    y=SALES,
    hue=PRODUCT_LINE,
    style=PRODUCT_LINE,
    markers=True,
    dashes=False,
    linewidth=2.5,
    markersize=8,
    markeredgecolor=PAGE_BG,
    markeredgewidth=1.3,
    errorbar=None,
    palette=IMPRINT_PALETTE[: len(lines)],
    ax=ax,
    zorder=2,
)

# Callout: the overall peak, found by a rule over df
ax.annotate(
    f"{lead} peaks in\n{month_name(peak[MONTH])} at {peak[SALES]:.0f}",
    xy=(peak[MONTH], peak[SALES]),
    xytext=(-92, 22),
    textcoords="offset points",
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
ax.set_ylabel(SALES, fontsize=10, color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)

# Set x-ticks to month names
month_ticks = np.sort(long_df[MONTH].unique())
ax.set_xticks(month_ticks)
ax.set_xticklabels([month_name(m) for m in month_ticks], fontsize=8)

# Subtle grid
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8)
ax.xaxis.grid(False)

# Refined L-shaped frame
sns.despine(ax=ax, offset=6, trim=False)

# Legend styling — sns.move_legend repositions seaborn's auto-built hue+style legend
sns.move_legend(ax, loc="upper left", title=PRODUCT_LINE, title_fontsize=9, fontsize=8, framealpha=0.95)

fig.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
