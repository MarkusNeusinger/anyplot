"""anyplot.ai
parallel-basic: Basic Parallel Coordinates Plot
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os
import sys


# Prevent local matplotlib.py from shadowing the installed matplotlib package
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != os.path.dirname(os.path.abspath(__file__))]

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.lines import Line2D


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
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
        "grid.alpha": 0.15,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Columns: set these to your table's column names
DIMENSIONS = ["Learning Rate", "Batch Size", "Dropout", "Weight Decay", "Val. Accuracy (%)"]  # role: dimension_
OPTIMIZER = "Optimizer"  # role: category

# Constants
LEARNING_RATE, BATCH_SIZE, DROPOUT, WEIGHT_DECAY, VAL_ACCURACY = DIMENSIONS
LOG_SCALED = [LEARNING_RATE, WEIGHT_DECAY]  # log-normal hyperparameters: scale their logarithm to 0-1
RANGE_FORMAT = {LEARNING_RATE: ".1e", BATCH_SIZE: ".0f", DROPOUT: ".2f", WEIGHT_DECAY: ".1e", VAL_ACCURACY: ".0f"}

# Data: replace this block with your own table, for example df = pd.read_csv("runs.csv")
# Synthetic hyperparameter search runs across three optimizers, each ending in a validation accuracy.
rng = np.random.default_rng(42)
n_per_optimizer = 30

configs = {
    "Adam": {
        "lr_mean": np.log(0.0015),
        "lr_sigma": 0.5,
        "batch_choices": [16, 32, 64, 128],
        "batch_p": [0.15, 0.35, 0.35, 0.15],
        "dropout_mean": 0.18,
        "dropout_sd": 0.08,
        "wd_mean": np.log(1.0e-4),
        "wd_sigma": 1.0,
        "acc_mean": 0.91,
        "acc_sd": 0.025,
    },
    "RMSprop": {
        "lr_mean": np.log(0.005),
        "lr_sigma": 0.55,
        "batch_choices": [32, 64, 128],
        "batch_p": [0.25, 0.5, 0.25],
        "dropout_mean": 0.24,
        "dropout_sd": 0.10,
        "wd_mean": np.log(3.0e-4),
        "wd_sigma": 1.0,
        "acc_mean": 0.85,
        "acc_sd": 0.04,
    },
    "SGD": {
        "lr_mean": np.log(0.03),
        "lr_sigma": 0.6,
        "batch_choices": [64, 128, 256],
        "batch_p": [0.3, 0.4, 0.3],
        "dropout_mean": 0.30,
        "dropout_sd": 0.12,
        "wd_mean": np.log(1.0e-3),
        "wd_sigma": 1.0,
        "acc_mean": 0.79,
        "acc_sd": 0.05,
    },
}

frames = []
for optimizer, cfg in configs.items():
    lr = np.clip(rng.lognormal(cfg["lr_mean"], cfg["lr_sigma"], n_per_optimizer), 1.0e-4, 3.0e-1)
    batch = rng.choice(cfg["batch_choices"], size=n_per_optimizer, p=cfg["batch_p"])
    dropout = np.clip(rng.normal(cfg["dropout_mean"], cfg["dropout_sd"], n_per_optimizer), 0.0, 0.6)
    weight_decay = np.clip(rng.lognormal(cfg["wd_mean"], cfg["wd_sigma"], n_per_optimizer), 1.0e-6, 1.0e-2)
    val_accuracy = np.clip(rng.normal(cfg["acc_mean"], cfg["acc_sd"], n_per_optimizer), 0.5, 0.99)
    frames.append(
        pd.DataFrame(
            {
                OPTIMIZER: optimizer,
                LEARNING_RATE: lr,
                BATCH_SIZE: batch,
                DROPOUT: dropout,
                WEIGHT_DECAY: weight_decay,
                VAL_ACCURACY: val_accuracy * 100,
            }
        )
    )
df = pd.concat(frames, ignore_index=True)

# Plot: reads only df and the constants above
dimension_cols = list(DIMENSIONS)
outcome_col = dimension_cols[-1]

# Order predictor axes by correlation strength with the outcome so adjacent axes reveal relationships
corr_to_outcome = df[dimension_cols].corr()[outcome_col].drop(outcome_col)
axis_order = corr_to_outcome.abs().sort_values(ascending=False).index.tolist() + [outcome_col]

# Bring every axis to 0-1; log-normal columns are scaled on their logarithm so lines spread along them
scaled = df[axis_order].copy()
for col in LOG_SCALED:
    scaled[col] = np.log10(df[col])
scaled = (scaled - scaled.min()) / (scaled.max() - scaled.min())
scaled[OPTIMIZER] = df[OPTIMIZER]
df_long = (
    scaled.rename_axis("run")
    .reset_index()
    .melt(id_vars=[OPTIMIZER, "run"], value_vars=axis_order, var_name="dimension", value_name="normalized_value")
)

groups = df[OPTIMIZER].unique().tolist()
palette = {g: IMPRINT_PALETTE[i] for i, g in enumerate(groups)}

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

for group in groups:
    sns.lineplot(
        data=df_long[df_long[OPTIMIZER] == group],
        x="dimension",
        y="normalized_value",
        units="run",
        estimator=None,
        color=palette[group],
        alpha=0.4,
        linewidth=1.3,
        ax=ax,
        legend=False,
    )

# Vertical axis lines at each dimension
for i in range(len(axis_order)):
    ax.axvline(x=i, color=INK_SOFT, linewidth=1.0, alpha=0.4, zorder=0)

# Style: each axis name carries its original range
tick_labels = [
    "\n".join(
        [
            f"{col},\nlog scale" if col in LOG_SCALED else col,
            f"({df[col].min():{RANGE_FORMAT.get(col, '.3g')}} – {df[col].max():{RANGE_FORMAT.get(col, '.3g')}})",
        ]
    )
    for col in axis_order
]
ax.set_xticks(range(len(axis_order)))
ax.set_xticklabels(tick_labels, fontsize=8, color=INK_SOFT)
ax.tick_params(axis="y", labelsize=8, colors=INK_SOFT)

ax.set_xlabel("")
ax.set_ylabel("Normalized Value", fontsize=10, color=INK)
ax.set_title("parallel-basic · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.set_xlim(-0.3, len(axis_order) - 1 + 0.3)
ax.set_ylim(-0.05, 1.05)

ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)

ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)

legend_handles = [Line2D([0], [0], color=palette[g], linewidth=2.2, alpha=0.9, label=g) for g in groups]
legend = ax.legend(
    handles=legend_handles,
    title=OPTIMIZER,
    title_fontsize=9,
    fontsize=8,
    loc="upper left",
    bbox_to_anchor=(1.0, 1.02),
    framealpha=0.92,
    facecolor=ELEVATED_BG,
    edgecolor=INK_SOFT,
)
legend.get_title().set_color(INK)
for text in legend.get_texts():
    text.set_color(INK_SOFT)

fig.subplots_adjust(left=0.15, right=0.85, top=0.90, bottom=0.16)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
