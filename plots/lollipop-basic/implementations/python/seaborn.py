"""anyplot.ai
lollipop-basic: Basic Lollipop Chart
Library: seaborn 0.13.2 | Python 3.13.14
Quality: pending | Updated: 2026-07-01
"""

import os

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BRAND = "#009E73"  # Imprint palette position 1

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
CATEGORY = "Product Category"  # role: category
SALES = "Sales ($)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("sales.csv")
categories = [
    "Electronics",
    "Clothing",
    "Home & Garden",
    "Sports",
    "Books",
    "Toys",
    "Beauty",
    "Automotive",
    "Food & Grocery",
    "Health",
]
values = [85000, 72000, 58000, 45000, 42000, 38000, 35000, 28000, 25000, 18000]

df = pd.DataFrame({CATEGORY: categories, SALES: values})

# Plot
df = df.sort_values(SALES, ascending=True)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Stems: thin lines from baseline to marker
ax.hlines(y=df[CATEGORY], xmin=0, xmax=df[SALES], color=BRAND, linewidth=2.0, alpha=0.8, zorder=2)

# Markers: circular dots at each value
sns.scatterplot(
    data=df, x=SALES, y=CATEGORY, s=140, color=BRAND, edgecolor=PAGE_BG, linewidth=1.5, ax=ax, zorder=3, legend=False
)

# Style
title = "lollipop-basic · python · seaborn · anyplot.ai"
ax.set_xlabel(SALES, fontsize=10, color=INK)
ax.set_ylabel(CATEGORY, fontsize=10, color=INK)
ax.set_title(title, fontsize=12, fontweight="medium", color=INK, pad=12)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
ax.set_xlim(0, df[SALES].max() * 1.08)

ax.xaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)
ax.yaxis.grid(False)
ax.set_axisbelow(True)

sns.despine(ax=ax)
ax.spines["left"].set_color(INK_SOFT)
ax.spines["bottom"].set_color(INK_SOFT)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
