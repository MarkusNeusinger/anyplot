"""anyplot.ai
bar-basic: Basic Bar Chart
Library: matplotlib 3.10.9 | Python 3.13.13
Quality: pending | Updated: 2026-05-28
"""

import os

import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import pandas as pd


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: position 1 is the single bar color
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
DEPARTMENT = "Product Department"  # role: category
SALES = "Sales (USD)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("sales.csv")
df = pd.DataFrame(
    {
        DEPARTMENT: ["Electronics", "Clothing", "Home & Garden", "Sports", "Books", "Toys", "Beauty"],
        SALES: [48500, 32800, 27300, 35600, 15400, 21700, 29100],
    }
)

# Plot: reads only df and the constants above
table = df.sort_values(SALES, ascending=False, kind="stable")

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

bars = ax.bar(table[DEPARTMENT], table[SALES], color=IMPRINT_PALETTE[0], width=0.65)

# Value labels above bars
ax.bar_label(bars, labels=[f"${v:,.0f}" for v in table[SALES]], padding=5, fontsize=9, color=INK_SOFT)

# Style
ax.yaxis.set_major_formatter(ticker.StrMethodFormatter("${x:,.0f}"))
title = "bar-basic · python · matplotlib · anyplot.ai"
ax.set_title(title, fontsize=12, fontweight="medium", color=INK, pad=12)
ax.set_xlabel(DEPARTMENT, fontsize=10, color=INK)
ax.set_ylabel(SALES, fontsize=10, color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
ax.tick_params(axis="x", length=0)

ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)
ax.set_axisbelow(True)
ax.set_ylim(bottom=0, top=table[SALES].max() * 1.12)

for side in ("top", "right", "bottom"):
    ax.spines[side].set_visible(False)
ax.spines["left"].set_color(INK_SOFT)

fig.subplots_adjust(left=0.10, right=0.97, top=0.92, bottom=0.12)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
