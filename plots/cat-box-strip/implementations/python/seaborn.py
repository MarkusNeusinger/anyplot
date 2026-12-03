"""anyplot.ai
cat-box-strip: Box Plot with Strip Overlay
Library: seaborn 0.13.2 | Python 3.13.13
Quality: pending | Updated: 2026-05-13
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

# Imprint palette: green for the boxes, violet for the strip points
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
BATCH = "Manufacturing batch"  # role: category
STRENGTH = "Tensile strength (MPa)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("batches.csv")
np.random.seed(42)
batch_a = np.random.normal(75, 8, 40)  # centered, moderate spread
batch_b = np.random.normal(82, 5, 35)  # higher center, tight spread
batch_c = np.concatenate(
    [
        np.random.normal(68, 6, 30),  # main distribution
        [45, 48, 95, 97],  # outliers
    ]
)
batch_d = np.random.normal(70, 12, 45)  # wide spread
df = pd.DataFrame(
    {
        BATCH: ["Batch A"] * len(batch_a)
        + ["Batch B"] * len(batch_b)
        + ["Batch C"] * len(batch_c)
        + ["Batch D"] * len(batch_d),
        STRENGTH: np.concatenate([batch_a, batch_b, batch_c, batch_d]),
    }
)

# Plot: reads only df and the constants above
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

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Box layer: outliers are left to the strip layer, so no point is drawn twice
sns.boxplot(
    data=df,
    x=BATCH,
    y=STRENGTH,
    color=IMPRINT_PALETTE[0],
    width=0.5,
    linewidth=1.2,
    linecolor=INK_SOFT,
    fliersize=0,
    ax=ax,
)

# Strip layer: translucent points with page-colored rims
sns.stripplot(
    data=df,
    x=BATCH,
    y=STRENGTH,
    color=IMPRINT_PALETTE[1],
    size=4.5,
    alpha=0.7,
    jitter=0.2,
    edgecolor=PAGE_BG,
    linewidth=0.3,
    ax=ax,
)

# Style
ax.set_title("cat-box-strip · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.set_xlabel(BATCH, fontsize=10, color=INK)
ax.set_ylabel(STRENGTH, fontsize=10, color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.yaxis.grid(True, alpha=0.10, linewidth=0.8, color=INK)

# Shared value axis with padding, not forced to zero
pad = 0.08 * (df[STRENGTH].max() - df[STRENGTH].min())
ax.set_ylim(df[STRENGTH].min() - pad, df[STRENGTH].max() + pad)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
