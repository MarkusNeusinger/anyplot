"""anyplot.ai
lollipop-basic: Basic Lollipop Chart
Library: matplotlib 3.11.0 | Python 3.13.14
Quality: pending | Updated: 2026-07-01
"""

import os

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
CATEGORY = "Product Category"  # role: category
VALUE = "Sales (thousands)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("sales.csv")
df = pd.DataFrame(
    {
        CATEGORY: [
            "Electronics",
            "Clothing",
            "Home & Garden",
            "Sports",
            "Books",
            "Toys",
            "Beauty",
            "Automotive",
            "Food & Beverages",
            "Office Supplies",
        ],
        VALUE: [87, 72, 65, 58, 52, 45, 41, 38, 32, 25],
    }
)

# Plot: reads only df and the constants above
ranked = df.sort_values(VALUE, ascending=False)
x = np.arange(len(ranked))
values = ranked[VALUE].to_numpy()

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Stems from the zero baseline, thinner than the markers
ax.vlines(x, ymin=0, ymax=values, color=IMPRINT_PALETTE[0], linewidth=2.0, zorder=2)
ax.scatter(x, values, color=IMPRINT_PALETTE[0], s=90, zorder=3, edgecolors=PAGE_BG, linewidths=1.0)

# Value labels above each marker
for xi, v in zip(x, values, strict=True):
    ax.text(xi, v + values.max() * 0.03, f"{v:g}", ha="center", va="bottom", fontsize=9, color=INK_SOFT)

title = "lollipop-basic · python · matplotlib · anyplot.ai"
ax.set_title(title, fontsize=12, fontweight="medium", color=INK, pad=8)
ax.set_xlabel(CATEGORY, fontsize=10, color=INK)
ax.set_ylabel(VALUE, fontsize=10, color=INK)

ax.set_xticks(x, ranked[CATEGORY], rotation=45, ha="right", fontsize=9)
ax.tick_params(axis="both", labelsize=9, colors=INK_SOFT, labelcolor=INK_SOFT)
ax.set_ylim(0, values.max() * 1.12)
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{v:.0f}"))

ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)

ax.yaxis.grid(True, alpha=0.15, color=INK, linewidth=0.8)
ax.set_axisbelow(True)

# Manual margins: bbox_inches stays None to keep the exact canvas size
fig.subplots_adjust(left=0.10, right=0.97, top=0.91, bottom=0.31)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
