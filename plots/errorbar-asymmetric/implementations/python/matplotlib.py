"""anyplot.ai
errorbar-asymmetric: Asymmetric Error Bars Plot
Library: matplotlib 3.10.9 | Python 3.13.13
Quality: pending | Updated: 2026-05-13
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
MONTH = "Month"  # role: x
SALES = "Sales (thousands USD)"  # role: y
ERROR_LOWER = "Lower error (thousands USD)"  # role: error_lower
ERROR_UPPER = "Upper error (thousands USD)"  # role: error_upper

# Data: replace this block with your own table, for example df = pd.read_csv("sales.csv")
# Monthly sales with asymmetric 10th-90th percentile bounds: shorter lower arms, longer upper arms
df = pd.DataFrame(
    {
        MONTH: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug"],
        SALES: [42, 55, 48, 61, 73, 68, 82, 78],
        ERROR_LOWER: [5, 8, 6, 9, 7, 10, 8, 6],
        ERROR_UPPER: [12, 15, 10, 18, 14, 20, 16, 12],
    }
)

# Plot: reads only df and the constants above
x = np.arange(len(df))
low = df[SALES] - df[ERROR_LOWER]
high = df[SALES] + df[ERROR_UPPER]
pad = (high.max() - low.min()) * 0.08

title = "errorbar-asymmetric · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

ax.errorbar(
    x,
    df[SALES],
    yerr=[df[ERROR_LOWER], df[ERROR_UPPER]],
    fmt="o",
    markersize=11,
    color=IMPRINT_PALETTE[0],
    ecolor=IMPRINT_PALETTE[0],
    elinewidth=1.8,
    capsize=5,
    capthick=1.8,
    alpha=0.9,
    label="Median with 10th-90th percentile bounds",
)

# Subtle fill to show confidence region
ax.fill_between(x, low, high, alpha=0.15, color=IMPRINT_PALETTE[0])

ax.set_xticks(x, df[MONTH])
ax.set_ylim(low.min() - pad, high.max() + pad)
ax.set_xlabel(MONTH, fontsize=10, color=INK)
ax.set_ylabel(SALES, fontsize=10, color=INK)
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)
ax.set_axisbelow(True)

leg = ax.legend(fontsize=8, loc="upper left", framealpha=0.95)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
