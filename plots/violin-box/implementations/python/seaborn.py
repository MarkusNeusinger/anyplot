""" anyplot.ai
violin-box: Violin Plot with Embedded Box Plot
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 84/100 | Updated: 2026-12-05
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette - first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Theme-adaptive chrome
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

# Columns
LOT = "Production Lot"  # role: group
SCORE = "Quality Score (0-100)"  # role: value

# Data
np.random.seed(42)
lots = ["Lot 2401", "Lot 2402", "Lot 2403", "Lot 2404"]
normal = np.random.normal(75, 8, 120)  # symmetric
bimodal = np.concatenate([np.random.normal(60, 5, 60), np.random.normal(80, 5, 60)])  # two modes
right_skewed = np.random.exponential(10, 120) + 50
left_skewed = 95 - np.random.exponential(10, 120)
df = pd.DataFrame({SCORE: np.concatenate([normal, bimodal, right_skewed, left_skewed]), LOT: np.repeat(lots, 120)})

# Plot
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)
n_lots = df[LOT].nunique()

sns.violinplot(
    data=df,
    x=LOT,
    y=SCORE,
    hue=LOT,
    palette=IMPRINT_PALETTE[:n_lots],
    inner="box",
    inner_kws={"box_width": 6, "whis_width": 2, "color": "#1A1A17", "marker": "o", "markersize": 4},
    cut=0,
    linewidth=1.2,
    linecolor=INK_SOFT,
    saturation=1.0,
    legend=False,
    ax=ax,
)

ax.set_title("violin-box · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium")
ax.set_xlabel(LOT, fontsize=10)
ax.set_ylabel(SCORE, fontsize=10)
ax.tick_params(axis="both", labelsize=8)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8)
ax.set_axisbelow(True)
sns.despine(ax=ax)

# Save
plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
