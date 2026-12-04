""" anyplot.ai
step-basic: Basic Step Plot
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 82/100 | Updated: 2026-12-04
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Theme tokens (Imprint — see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: first series is always brand green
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
        "grid.alpha": 0.12,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Columns: set these to your table's column names
WEEK = "Week"  # role: x
STOCK = "Units in Stock"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("stock.csv")
# Warehouse inventory of one product, held flat between weekly checks; restocks create the jumps
df = pd.DataFrame({WEEK: np.arange(1, 14), STOCK: [500, 460, 410, 650, 600, 540, 480, 700, 640, 580, 510, 440, 380]})

# Plot
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)

# Post-style steps: each stock level holds from its week until the next check
sns.lineplot(
    data=df,
    x=WEEK,
    y=STOCK,
    color=IMPRINT_PALETTE[0],
    drawstyle="steps-post",
    linewidth=2.5,
    marker="o",
    markersize=9,
    markeredgecolor=PAGE_BG,
    markeredgewidth=1.5,
    ax=ax,
)

ax.set_title("step-basic · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium")
ax.set_xticks(df[WEEK])
ax.set_ylim(0, df[STOCK].max() * 1.12)
ax.set_xlabel(WEEK, fontsize=10)
ax.set_ylabel(STOCK, fontsize=10)
ax.tick_params(axis="both", labelsize=8)
ax.yaxis.grid(True, linewidth=0.8)
sns.despine(ax=ax)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
