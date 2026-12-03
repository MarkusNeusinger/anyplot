"""anyplot.ai
bar-stacked: Stacked Bar Chart
Library: seaborn 0.13.2 | Python 3.13.13
Quality: pending | Updated: 2026-05-09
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

# Imprint palette: all eight positions, one per component in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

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
MONTH = "Month"  # role: category
PRODUCT = "Product category"  # role: component
SALES = "Sales (Thousands $)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("sales.csv")
months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun"]
sales_by_product = {
    "Electronics": [120, 135, 145, 160, 175, 190],
    "Clothing": [85, 70, 95, 110, 90, 75],
    "Home & Garden": [45, 55, 80, 95, 85, 60],
    "Sports": [35, 40, 55, 70, 85, 65],
}
df = pd.DataFrame(
    {
        MONTH: pd.Categorical(months * len(sales_by_product), categories=months, ordered=True),
        PRODUCT: [product for product in sales_by_product for _ in months],
        SALES: [value for values in sales_by_product.values() for value in values],
    }
)

# Plot: reads only df and the constants above
# Largest component at the bottom: seaborn stacks the first hue level on top, so list them smallest first
bottom_to_top = df.groupby(PRODUCT)[SALES].sum().sort_values(ascending=False).index.tolist()
hue_order = bottom_to_top[::-1]
colors = {product: IMPRINT_PALETTE[i] for i, product in enumerate(bottom_to_top)}
totals = df.groupby(MONTH, observed=True)[SALES].sum()

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)

sns.histplot(
    data=df,
    x=MONTH,
    weights=SALES,
    hue=PRODUCT,
    hue_order=hue_order,
    multiple="stack",
    palette=colors,
    shrink=0.7,
    alpha=1,
    edgecolor=PAGE_BG,
    linewidth=0.8,
    ax=ax,
)

# Stack totals above each bar, offset in points so they clear the top segment
for i, total in enumerate(totals):
    ax.annotate(
        f"${total:g}K",
        xy=(i, total),
        xytext=(0, 4),
        textcoords="offset points",
        ha="center",
        va="bottom",
        fontsize=8,
        fontweight="bold",
        color=INK,
    )

ax.set_title("bar-stacked · python · seaborn · anyplot.ai", fontsize=12, fontweight="bold", color=INK)
ax.set_xlabel(MONTH, fontsize=10)
ax.set_ylabel(SALES, fontsize=10)
ax.tick_params(axis="both", labelsize=8)
ax.set_ylim(0, totals.max() * 1.12)
ax.yaxis.grid(True, linewidth=0.6)
ax.xaxis.grid(False)
ax.set_axisbelow(True)
sns.despine(ax=ax)

sns.move_legend(ax, "upper left", bbox_to_anchor=(1.02, 1), title=PRODUCT, fontsize=8, title_fontsize=9)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
