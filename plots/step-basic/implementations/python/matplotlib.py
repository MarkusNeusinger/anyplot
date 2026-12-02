""" anyplot.ai
step-basic: Basic Step Plot
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-02
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "#1A1A17" if THEME == "light" else "#F0EFE8"

# Imprint palette: position 1 for the single series
BRAND = "#009E73"

# Columns: set these to your table's column names
MONTH = "Month (1 = January)"  # role: x
SALES = "Cumulative Sales (thousand USD)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("sales.csv")
monthly_sales = [45, 52, 48, 61, 55, 72, 68, 85, 78, 92, 88, 105]
df = pd.DataFrame({MONTH: np.arange(1, 13), SALES: np.cumsum(monthly_sales)})

# Plot: reads only df and the constants above
# 'post' style: each cumulative total holds from its month until the next one
x = df[MONTH].to_numpy()
y = df[SALES].to_numpy()
edges = np.append(x, x[-1] + 1)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

ax.stairs(y, edges, baseline=None, color=BRAND, linewidth=2.5)
ax.scatter(x, y, s=90, color=BRAND, edgecolors=PAGE_BG, linewidth=1.2, zorder=5)

# Style
title = "step-basic · python · matplotlib · anyplot.ai"
ax.set_title(title, fontsize=12, fontweight="medium", color=INK)
ax.set_xlabel(MONTH, fontsize=10, color=INK)
ax.set_ylabel(SALES, fontsize=10, color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)

ax.set_xticks(x)
ax.set_xlim(edges[0] - 0.4, edges[-1] + 0.4)
ax.set_ylim(y.min() - 0.08 * (y.max() - y.min()), y.max() + 0.08 * (y.max() - y.min()))

ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)

ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=GRID)
ax.set_axisbelow(True)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)  # bbox_inches stays default (None)
