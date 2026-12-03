"""anyplot.ai
violin-box: Violin Plot with Embedded Box Plot
Library: seaborn 0.13.2 | Python 3.13.13
Quality: pending | Updated: 2026-05-12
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

# Column constants
BATCH = "Production Lot"  # role: group
SCORE = "Quality Score (0-100)"  # role: value

# Data - product quality scores across production lots
np.random.seed(42)
n_per_lot = 120
lot_a = np.random.normal(75, 8, n_per_lot)  # normal
lot_b = np.concatenate([np.random.normal(60, 5, 60), np.random.normal(80, 5, 60)])  # bimodal
lot_c = np.random.exponential(10, n_per_lot) + 50  # right-skewed
lot_d = 95 - np.random.exponential(10, n_per_lot)  # left-skewed
lot_names = ["Lot 4101", "Lot 4102", "Lot 4103", "Lot 4104"]
df = pd.DataFrame({SCORE: np.concatenate([lot_a, lot_b, lot_c, lot_d]), BATCH: np.repeat(lot_names, n_per_lot)})

# Plot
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

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)

n_lots = df[BATCH].nunique()
sns.violinplot(
    data=df,
    x=BATCH,
    y=SCORE,
    hue=BATCH,
    palette=IMPRINT_PALETTE[:n_lots],
    inner="box",
    cut=0,
    linewidth=1.2,
    linecolor=INK,
    inner_kws={"color": INK, "box_width": 6, "whis_width": 2, "markerfacecolor": PAGE_BG, "markeredgecolor": PAGE_BG},
    saturation=1.0,
    legend=False,
    ax=ax,
)

ax.set_title("violin-box · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium")
ax.set_xlabel(BATCH, fontsize=10)
ax.set_ylabel(SCORE, fontsize=10)
ax.tick_params(axis="both", labelsize=9)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8)
ax.set_axisbelow(True)
sns.despine(ax=ax)

# Save
plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
