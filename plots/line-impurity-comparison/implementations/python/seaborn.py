""" anyplot.ai
line-impurity-comparison: Gini Impurity vs Entropy Comparison
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 89/100 | Updated: 2026-12-04
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")

PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
PROB = "Probability (p)"  # role: p
IMPURITY = "Impurity"  # role: extra
CRITERION = "Splitting criterion"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("impurity.csv")
p = np.linspace(0, 1, 501)
gini = 2 * p * (1 - p)
# Entropy with edge-case handling (0 * log2(0) -> 0 by convention); a binary entropy peaks at 1
inner = (p > 0) & (p < 1)
entropy = np.zeros_like(p)
entropy[inner] = -p[inner] * np.log2(p[inner]) - (1 - p[inner]) * np.log2(1 - p[inner])
df = pd.DataFrame(
    {
        PROB: np.concatenate([p, p]),
        IMPURITY: np.concatenate([gini, entropy]),
        CRITERION: ["Gini: 2p(1−p)"] * len(p) + ["Entropy: −p log₂p − (1−p) log₂(1−p)"] * len(p),
    }
)

# Plot
# Canvas: landscape 3200×1800 px (8 × 400 = 3200, 4.5 × 400 = 1800)
# Do NOT pass bbox_inches='tight' to savefig — see prompts/library/seaborn.md "Canvas"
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
        "grid.color": INK_MUTED,
        "grid.alpha": 0.12,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)

criteria = list(df[CRITERION].unique())
colors = dict(zip(criteria, IMPRINT_PALETTE, strict=False))
wide = df.pivot_table(index=PROB, columns=CRITERION, values=IMPURITY, sort=False)

# Shaded region between the two curves to show where the criteria differ
ax.fill_between(
    wide.index, wide[criteria[0]], wide[criteria[1]], alpha=0.12, color=colors[criteria[0]], linewidth=0, zorder=1
)

# hue+style on one column: seaborn merges color and dash into one legend handle
sns.lineplot(data=df, x=PROB, y=IMPURITY, hue=CRITERION, style=CRITERION, palette=colors, linewidth=2.5, ax=ax)

# Peak of each curve, found from the data (both sit at the same p)
peak_p = wide[criteria[1]].idxmax()
ax.plot(
    [peak_p, peak_p],
    [wide.loc[peak_p, criteria[0]], wide.loc[peak_p, criteria[1]]],
    "o",
    color=INK,
    markersize=5,
    zorder=5,
)
ax.annotate(
    f"Max impurity at p = {peak_p:.1f}",
    xy=(peak_p, wide.loc[peak_p, criteria[1]]),
    xytext=(peak_p, wide[criteria[1]].max() + 0.14),
    ha="center",
    fontsize=9,
    color=INK,
    va="center",
    arrowprops={"arrowstyle": "->", "color": INK_MUTED, "lw": 1.2, "shrinkB": 6},
    bbox={"boxstyle": "round,pad=0.4", "facecolor": ELEVATED_BG, "edgecolor": INK_SOFT, "alpha": 0.92, "lw": 0.8},
)

# Light y-only grid, labels and title
ax.yaxis.grid(True, alpha=0.12, linewidth=0.8)
ax.set_xlabel(PROB, fontsize=10, labelpad=8)
ax.set_ylabel(IMPURITY, fontsize=10, labelpad=8)
ax.set_title("line-impurity-comparison · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", pad=14)
ax.tick_params(axis="both", labelsize=8)
ax.set_xlim(df[PROB].min(), df[PROB].max())
ax.set_ylim(-0.02, 1.25)
sns.despine(ax=ax, top=True, right=True)

# Legend below the arches, clear of both curves
legend = ax.legend(
    title=CRITERION, title_fontsize=8, fontsize=8, loc="lower center", framealpha=0.95, fancybox=False, borderpad=0.8
)
legend.get_frame().set_linewidth(0.8)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
