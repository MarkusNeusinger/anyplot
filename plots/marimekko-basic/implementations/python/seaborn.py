""" anyplot.ai
marimekko-basic: Basic Marimekko Chart
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 88/100 | Updated: 2026-12-05
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import to_rgb


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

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
        "grid.alpha": 0.10,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Imprint palette — canonical order, first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
LABEL_DARK = "#1A1A17"  # value-label ink on light fills (fills don't change with the theme)
LABEL_LIGHT = "#FFFFFF"  # value-label ink on dark fills
MIN_LABEL_SHARE = 0.12  # segments thinner than this share of their bar stay unlabeled


def luminance(color):
    """WCAG relative luminance of a matplotlib color."""
    channels = np.array(to_rgb(color))
    linear = np.where(channels <= 0.03928, channels / 12.92, ((channels + 0.055) / 1.055) ** 2.4)
    return float(linear @ [0.2126, 0.7152, 0.0722])


# Columns: set these to your table's column names
REGION = "Region"  # role: x_category
PRODUCT = "Product Line"  # role: y_category
REVENUE = "Revenue (billion USD)"  # role: value

# Data: revenue (billion USD) per region and product line; replace with your own table,
# for example df = pd.read_csv("revenue.csv")
revenue = {
    "North America": [45, 32, 28, 25],
    "Europe": [38, 42, 35, 22],
    "Asia Pacific": [65, 48, 52, 38],
    "Latin America": [18, 15, 22, 12],
    "Middle East": [12, 8, 15, 10],
}
product_lines = ["Electronics", "Apparel", "Food & Beverage", "Home Goods"]
df = pd.DataFrame(
    [
        {REGION: region, PRODUCT: product, REVENUE: value}
        for region, values in revenue.items()
        for product, value in zip(product_lines, values, strict=True)
    ]
)

# Plot: reads only df and the constants above
regions = list(df[REGION].dropna().unique())
products = list(df[PRODUCT].dropna().unique())

# Bar widths: each region's share of the grand total, laid side by side from 0 to 1
region_totals = df.groupby(REGION, sort=False)[REVENUE].sum().reindex(regions)
widths = region_totals / region_totals.sum()
edges = np.concatenate([[0.0], widths.cumsum().to_numpy()])
centers = (edges[:-1] + edges[1:]) / 2

# Segment heights: each product's share within its region
X_CENTER = "Bar center"
SHARE = "Share of region"
plot_df = df.copy()
plot_df[X_CENTER] = df[REGION].map(dict(zip(regions, centers, strict=True)))
plot_df[SHARE] = df[REVENUE] / df[REGION].map(region_totals)

# A weighted histogram whose bins are the variable-width columns: seaborn stacks the
# product shares into full-height bars. Its stack starts with the last hue level, so
# the hue order is reversed to put the first product at the bottom.
product_colors = dict(zip(products, sns.color_palette(IMPRINT_PALETTE, n_colors=len(products)), strict=False))
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)
sns.histplot(
    data=plot_df,
    x=X_CENTER,
    weights=SHARE,
    hue=PRODUCT,
    hue_order=products[::-1],
    palette=product_colors,
    bins=list(edges),  # a list: histplot compares bins with "auto", which fails for an array
    multiple="stack",
    stat="count",
    shrink=1,
    alpha=1,
    edgecolor="white",
    linewidth=1,
    ax=ax,
)

# Value labels on the larger segments, in the ink that contrasts more with each fill
for container, product in zip(ax.containers, products, strict=True):
    fill_lum = luminance(product_colors[product])
    contrast_white = 1.05 / (fill_lum + 0.05)
    contrast_dark = (fill_lum + 0.05) / (luminance(LABEL_DARK) + 0.05)
    shares = [patch.get_height() for patch in container]
    labels = [
        f"${share * total:.0f}B" if share > MIN_LABEL_SHARE else ""
        for share, total in zip(shares, region_totals, strict=True)
    ]
    ax.bar_label(
        container,
        labels=labels,
        label_type="center",
        fontsize=8,
        fontweight="bold",
        color=LABEL_LIGHT if contrast_white >= contrast_dark else LABEL_DARK,
    )

ax.set_xlim(0, 1)
ax.set_ylim(0, 1)

# Region names with their totals centered under each bar; alternate rows keep the
# labels of narrow neighbouring bars apart
ax.set_xticks(centers)
ax.set_xticklabels([])
ax.tick_params(axis="x", length=0)
stagger_y = [-0.03, -0.12]
for i, region in enumerate(regions):
    ax.text(
        centers[i],
        stagger_y[i % 2],
        f"{region}\n${region_totals[region]:.0f}B",
        transform=ax.get_xaxis_transform(),
        ha="center",
        va="top",
        fontsize=8,
        color=INK_SOFT,
    )

ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
ax.set_yticklabels(["0%", "25%", "50%", "75%", "100%"], fontsize=8)
ax.set_xlabel(f"{REGION} (width ∝ total revenue)", fontsize=10, labelpad=50)
ax.set_ylabel("Product Mix (%)", fontsize=10)
ax.set_title("marimekko-basic · python · seaborn · anyplot.ai", fontsize=12, fontweight="bold", color=INK, pad=12)

sns.move_legend(ax, "upper left", bbox_to_anchor=(1.02, 1), fontsize=8, title=PRODUCT, title_fontsize=8, frameon=True)

ax.yaxis.grid(True, alpha=0.10, linewidth=0.4, linestyle="-")
ax.set_axisbelow(True)
sns.despine(ax=ax, top=True, right=True)

fig.subplots_adjust(left=0.09, right=0.80, top=0.90, bottom=0.22)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
