"""anyplot.ai
marimekko-basic: Basic Marimekko Chart
Library: matplotlib 3.11.1 | Python 3.13.14
Quality: pending | Updated: 2026-07-24
"""

import os

import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per y category in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
# Segment label ink per palette position, chosen by contrast against each fill
LABEL_INK = ["white", INK, "white", INK, "white", INK, "white", INK]

# Constants
MIN_LABEL_SHARE = 0.12  # segments thinner than this share of their bar stay unlabeled

# Columns: set these to your table's column names
REGION = "Region"  # role: x_category
PRODUCT = "Product line"  # role: y_category
REVENUE = "Revenue (million USD)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("revenue.csv")
df = pd.DataFrame(
    {
        REGION: ["North America", "Europe", "Asia Pacific", "Latin America"] * 4,
        PRODUCT: ["Electronics"] * 4 + ["Apparel"] * 4 + ["Home & Garden"] * 4 + ["Sports"] * 4,
        REVENUE: [120, 85, 200, 35, 80, 110, 150, 45, 60, 70, 80, 25, 40, 35, 70, 15],
    }
)

# Plot: reads only df and the constants above
table = df.pivot_table(index=PRODUCT, columns=REGION, values=REVENUE, sort=False, aggfunc="sum")
column_totals = table.sum(axis=0)
bar_widths = (column_totals / column_totals.sum()).to_numpy()
lefts = np.concatenate([[0], np.cumsum(bar_widths)[:-1]])
centers = lefts + bar_widths / 2
shares = table / column_totals

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Cream halo crisps up dark ink labels on the lighter fills
ink_stroke = [pe.withStroke(linewidth=2.5, foreground=PAGE_BG)]

bottoms = np.zeros(len(table.columns))
for i, product in enumerate(table.index):
    heights = shares.loc[product].fillna(0).to_numpy()
    ax.bar(
        centers,
        heights,
        width=bar_widths * 0.98,
        bottom=bottoms,
        color=IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)],
        edgecolor=PAGE_BG,
        linewidth=1.5,
        label=product,
        zorder=2,
    )
    for j, region in enumerate(table.columns):
        if heights[j] > MIN_LABEL_SHARE:
            ax.text(
                centers[j],
                bottoms[j] + heights[j] / 2,
                f"${table.loc[product, region]:.0f}M",
                ha="center",
                va="center",
                fontsize=9,
                fontweight="bold",
                color=LABEL_INK[i % len(LABEL_INK)],
                path_effects=ink_stroke if LABEL_INK[i % len(LABEL_INK)] == INK else None,
                zorder=3,
            )
    bottoms = bottoms + heights

# Style
title = "marimekko-basic · python · matplotlib · anyplot.ai"
ax.set_title(title, fontsize=12, fontweight="medium", color=INK, pad=24)
ax.text(
    0.5,
    1.025,
    "Bar width = regional revenue total · Segment height = product share",
    transform=ax.transAxes,
    ha="center",
    va="bottom",
    fontsize=9,
    color=INK_SOFT,
)

ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.set_xticks(centers, [f"{region}\n(${total:.0f}M)" for region, total in column_totals.items()])
ax.tick_params(axis="x", labelsize=10, colors=INK, length=0, pad=6)
for label in ax.get_xticklabels():
    label.set_fontweight("bold")
ax.set_xlabel(REGION, fontsize=10, color=INK, labelpad=8)
ax.set_ylabel(f"Share of total {REVENUE.split(' (')[0].lower()} within {REGION.lower()}", fontsize=10, color=INK)
ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0], ["0%", "25%", "50%", "75%", "100%"])
ax.tick_params(axis="y", labelsize=8, colors=INK_SOFT)

# Legend below the chart, horizontal layout
leg = ax.legend(
    loc="upper center",
    bbox_to_anchor=(0.5, -0.3),
    ncol=len(table.index),
    fontsize=8,
    title=PRODUCT,
    title_fontsize=8,
    frameon=True,
)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)
leg.get_title().set_color(INK_SOFT)

# Grid and spines
ax.yaxis.grid(True, alpha=0.10, linewidth=0.8, color=INK)
ax.set_axisbelow(True)
for side in ("top", "right", "bottom"):
    ax.spines[side].set_visible(False)
ax.spines["left"].set_color(INK_SOFT)

fig.subplots_adjust(left=0.08, right=0.97, top=0.86, bottom=0.32)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
