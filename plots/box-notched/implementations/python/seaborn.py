"""anyplot.ai
box-notched: Notched Box Plot
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, canonical order, first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Setup theme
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

# Columns: set these to your table's column names
COHORT = "Student Cohort"  # role: category
SCORE = "Test Score (%)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("scores.csv")
np.random.seed(42)
cohort_scores = {
    # strong performance, tight cluster
    "Fall 2022 intake": np.clip(np.random.normal(82, 8, 85), 0, 100),
    # moderate performance, a few high scorers
    "Spring 2023 intake": np.concatenate([np.clip(np.random.normal(75, 12, 75), 0, 100), [95, 96, 98]]),
    # wide variation in performance
    "Fall 2023 intake": np.clip(np.random.normal(70, 15, 80), 0, 100),
    # lower performance, tight clustering
    "Spring 2024 intake": np.clip(np.random.normal(68, 9, 70), 0, 100),
}
df = pd.DataFrame(
    {
        COHORT: np.repeat(list(cohort_scores), [len(v) for v in cohort_scores.values()]),
        SCORE: np.concatenate(list(cohort_scores.values())),
    }
)

# Plot
n_cohorts = df[COHORT].nunique()
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)

# Notched box plot on the Imprint palette; mean diamonds sit alongside the
# notched median so a skewed mean (e.g. Cohort B's high-scoring outliers)
# reads at a glance without needing text annotations.
sns.boxplot(
    data=df,
    x=COHORT,
    y=SCORE,
    hue=COHORT,
    palette=IMPRINT_PALETTE[:n_cohorts],
    notch=True,
    width=0.5,
    linewidth=1.6,
    boxprops={"alpha": 0.88},
    medianprops={"color": INK, "linewidth": 1.8},
    whiskerprops={"color": INK_SOFT},
    capprops={"color": INK_SOFT},
    showmeans=True,
    meanprops={"marker": "D", "markerfacecolor": ELEVATED_BG, "markeredgecolor": INK, "markersize": 7},
    fliersize=6,
    flierprops={"marker": "o", "markerfacecolor": INK_SOFT, "markeredgecolor": INK, "alpha": 0.6},
    ax=ax,
    legend=False,
)

# Styling
ax.set_title("box-notched · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.set_xlabel(COHORT, fontsize=10, color=INK)
ax.set_ylabel(SCORE, fontsize=10, color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)

# Remove top and right spines
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.spines["left"].set_color(INK_SOFT)
ax.spines["bottom"].set_color(INK_SOFT)

# Grid styling
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)
ax.set_axisbelow(True)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
