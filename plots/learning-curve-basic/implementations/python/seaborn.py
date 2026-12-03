"""anyplot.ai
learning-curve-basic: Model Learning Curve
Library: seaborn 0.13.2 | Python 3.13.13
Quality: pending | Updated: 2026-05-10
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

# Imprint palette: first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
TRAIN_SIZE = "Training set size (samples)"  # role: train_sizes
FOLD = "Fold"  # role: extra
TRAIN_SCORE = "Training"  # role: train_scores
VALIDATION_SCORE = "Validation"  # role: validation_scores

# Data: replace this block with your own table, for example df = pd.read_csv("learning_curve.csv")
# One row per fold, size and curve: cross-validated accuracy of a random forest classifier
rng = np.random.default_rng(42)
sizes = np.array([50, 100, 200, 400, 600, 800, 1000, 1200, 1500, 2000])
n_folds = 5
train_base = 0.98 - 0.03 * (sizes / sizes.max())
val_base = 0.65 + 0.25 * (1 - np.exp(-sizes / 500))
train_scores = np.clip(train_base + rng.normal(0, 0.01, (n_folds, len(sizes))), 0.85, 1.0)
validation_scores = np.clip(val_base + rng.normal(0, 0.02, (n_folds, len(sizes))), 0.55, 0.95)
df = pd.DataFrame(
    {
        TRAIN_SIZE: np.tile(sizes, n_folds),
        FOLD: np.repeat(np.arange(1, n_folds + 1), len(sizes)),
        TRAIN_SCORE: train_scores.ravel(),
        VALIDATION_SCORE: validation_scores.ravel(),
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

SCORE = "Accuracy (random forest, 5-fold CV)"
CURVE = "Curve"
long = df.melt(id_vars=[TRAIN_SIZE], value_vars=[TRAIN_SCORE, VALIDATION_SCORE], var_name=CURVE, value_name=SCORE)
n_curves = long[CURVE].nunique()
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
sns.lineplot(
    data=long,
    x=TRAIN_SIZE,
    y=SCORE,
    hue=CURVE,
    style=CURVE,
    markers=["o", "s"][:n_curves],
    dashes=False,
    palette=IMPRINT_PALETTE[:n_curves],
    estimator="mean",
    errorbar="sd",
    err_kws={"alpha": 0.2, "linewidth": 0},
    linewidth=2,
    markersize=6,
    ax=ax,
)

# Style
ax.set_title("learning-curve-basic · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.set_xlabel(TRAIN_SIZE, fontsize=10, color=INK)
ax.set_ylabel(SCORE, fontsize=10, color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
ax.legend(title=None, fontsize=8, loc="lower right", framealpha=0.95)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8)
sns.despine(ax=ax)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
