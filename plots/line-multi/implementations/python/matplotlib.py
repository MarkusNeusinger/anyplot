""" anyplot.ai
line-multi: Multi-Line Comparison Plot
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-02
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import patheffects


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per series in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
Y_LABEL = "Sales ($ thousands)"
LINESTYLES = ["-", "--", "-.", ":"]  # one style per series, cycled
MARKERS = ["o", "s", "^", "D"]

# Columns: set these to your table's column names
MONTH = "Month"  # role: x
PRODUCTS = ["Product A (Electronics)", "Product B (Appliances)", "Product C (Software)"]  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("sales.csv")
np.random.seed(42)
month_labels = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
# Product A: steady growth with seasonal bump in Q4
product_a = 50 + np.arange(12) * 3 + np.array([0, 0, 0, 0, 0, 5, 5, 0, 10, 15, 20, 25])
product_a = product_a + np.random.randn(12) * 3
# Product B: strong start, mid-year dip, recovery
product_b = 80 + np.array([0, -5, -10, -15, -20, -25, -20, -15, -10, -5, 0, 5])
product_b = product_b + np.random.randn(12) * 4
# Product C: new product launch, exponential growth
product_c = 20 + np.exp(np.arange(12) * 0.15) * 10
product_c = product_c + np.random.randn(12) * 2
df = pd.DataFrame({MONTH: month_labels, PRODUCTS[0]: product_a, PRODUCTS[1]: product_b, PRODUCTS[2]: product_c})

# Plot: reads only df and the constants above
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Soft halo (matplotlib patheffects) keeps lines legible where they cross the grid
halo = [patheffects.withStroke(linewidth=4, foreground=PAGE_BG)]

# One line per series, each with its own color, line style and marker
for i, product in enumerate(PRODUCTS):
    ax.plot(
        df[MONTH],
        df[product],
        color=IMPRINT_PALETTE[i],
        linewidth=3,
        marker=MARKERS[i % len(MARKERS)],
        markersize=9,
        label=product,
        linestyle=LINESTYLES[i % len(LINESTYLES)],
        path_effects=halo,
    )

# Highlight the highest value with an annotation
peak_row, peak_product = df[PRODUCTS].stack().idxmax()
peak_value = df.loc[peak_row, peak_product]
ax.annotate(
    f"${peak_value:.0f}K",
    xy=(df.loc[peak_row, MONTH], peak_value),
    xytext=(10, 15),
    textcoords="offset points",
    fontsize=9,
    color=INK_SOFT,
    bbox={"boxstyle": "round,pad=0.4", "facecolor": ELEVATED_BG, "edgecolor": INK_SOFT, "alpha": 0.9},
    arrowprops={"arrowstyle": "->", "connectionstyle": "arc3,rad=0", "color": INK_SOFT, "lw": 1.2},
)

# Style
title = "line-multi · python · matplotlib · anyplot.ai"
n = len(title)
title_fontsize = max(8, round(12 * 67 / n)) if n > 67 else 12
ax.set_xlabel(MONTH, fontsize=10, color=INK)
ax.set_ylabel(Y_LABEL, fontsize=10, color=INK)
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT, length=0)

# Grid
ax.yaxis.grid(True, alpha=0.12, linewidth=0.8, color=INK_SOFT)

# Spines
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)

# Legend
leg = ax.legend(fontsize=8, loc="upper left")
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
leg.get_frame().set_linewidth(0.8)
plt.setp(leg.get_texts(), color=INK_SOFT)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
