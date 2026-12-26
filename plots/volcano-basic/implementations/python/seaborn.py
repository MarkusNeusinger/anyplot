"""anyplot.ai
volcano-basic: Volcano Plot for Statistical Significance
Library: seaborn 0.13.2 | Python 3.14.11
Quality: pending | Updated: 2026-12-26
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import to_rgba


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Library setup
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

# Constants
PVAL_THRESHOLD = 1.3  # -log10(0.05)
FC_THRESHOLD = 1.0  # log2(2): a two-fold change
NOT_SIG, DOWN, UP = "Not significant", "Down-regulated", "Up-regulated"
# gray, blue, red; the gray is faint and small, the colored points stronger
STATUS_COLORS = {
    NOT_SIG: to_rgba(MUTED, 0.3),
    DOWN: to_rgba(IMPRINT_PALETTE[2], 0.85),
    UP: to_rgba(IMPRINT_PALETTE[4], 0.85),
}
STATUS_SIZES = {NOT_SIG: 9, DOWN: 30, UP: 30}

# Columns: set these to your table's column names
LOG2FC = "Log2 fold change (salt vs. control)"  # role: log2_fold_change
NEGLOG10P = "-Log10(p-value)"  # role: neg_log10_pvalue

# Data: replace this block with your own table, for example df = pd.read_csv("results.csv")
rng = np.random.default_rng(7)
n_null, n_up, n_down = 3760, 128, 112
# Unchanged transcripts: a broad base of small fold changes, mostly uniform raw p-values,
# plus a share of weakly responding ones that reach moderate significance
null_fc = rng.normal(0, 0.55, n_null)
null_y = -np.log10(rng.uniform(1e-4, 1, n_null))
weak = rng.random(n_null) < 0.12
null_y = np.where(weak, null_y + rng.gamma(1.5, 0.6, n_null) * (0.3 + np.abs(null_fc)), null_y)
# Responding transcripts: fold changes that start inside the cutoff and run beyond it, significance only
# loosely tied to size, so the arms grow out of the gray cloud and some responders stay gray
up_fc = FC_THRESHOLD - 0.4 + rng.gamma(1.6, 0.55, n_up)
down_fc = -(FC_THRESHOLD - 0.4 + rng.gamma(1.6, 0.55, n_down))
effect_fc = np.concatenate([up_fc, down_fc])
effect_y = rng.gamma(1.2, 1.0, effect_fc.size) * (0.5 + 1.4 * np.abs(effect_fc)) + rng.uniform(0, 0.8, effect_fc.size)
effect_y = np.where(effect_y > 11, 11 + rng.uniform(0, 1.0, effect_fc.size), effect_y)
df = pd.DataFrame({LOG2FC: np.concatenate([null_fc, effect_fc]), NEGLOG10P: np.concatenate([null_y, effect_y])})

# Plot: reads only df and the constants above
significant = df[NEGLOG10P] >= PVAL_THRESHOLD
status = np.select(
    [significant & (df[LOG2FC] > FC_THRESHOLD), significant & (df[LOG2FC] < -FC_THRESHOLD)], [UP, DOWN], default=NOT_SIG
)
df = df.assign(Status=status)
# Draw significant features last so they sit on top of the gray mass
df = df.iloc[np.argsort(df["Status"] != NOT_SIG, kind="stable")]

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

sns.scatterplot(
    data=df,
    x=LOG2FC,
    y=NEGLOG10P,
    hue="Status",
    hue_order=[NOT_SIG, DOWN, UP],
    palette=STATUS_COLORS,
    size="Status",
    sizes=STATUS_SIZES,
    edgecolor="none",
    ax=ax,
)

# Threshold lines
ax.axhline(PVAL_THRESHOLD, color=INK_SOFT, linestyle="--", linewidth=1, alpha=0.6)
ax.axvline(FC_THRESHOLD, color=INK_SOFT, linestyle="--", linewidth=1, alpha=0.6)
ax.axvline(-FC_THRESHOLD, color=INK_SOFT, linestyle="--", linewidth=1, alpha=0.6)

# Style
ax.set_title(
    "Barley Roots under Salt · volcano-basic · python · seaborn · anyplot.ai",
    fontsize=12,
    fontweight="medium",
    color=INK,
    pad=48,
)
ax.set_xlabel(LOG2FC, fontsize=10)
ax.set_ylabel(NEGLOG10P, fontsize=10)
ax.tick_params(axis="both", labelsize=8)
sns.despine(ax=ax)
# Legend above the axes, between the title and the plot, clear of points and threshold lines
legend = ax.legend(
    title="Significance status",
    fontsize=8,
    title_fontsize=9,
    loc="lower center",
    bbox_to_anchor=(0.5, 1.0),
    ncols=3,
    framealpha=0.95,
)
legend.get_frame().set_facecolor(ELEVATED_BG)

plt.tight_layout()

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
