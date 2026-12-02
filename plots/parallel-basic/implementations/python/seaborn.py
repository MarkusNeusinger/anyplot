"""anyplot.ai
parallel-basic: Basic Parallel Coordinates Plot
Library: seaborn 0.13.2 | Python 3.13.14
Quality: pending | Updated: 2026-07-24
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
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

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
OPTIMIZER = "Optimizer"  # role: category
DIMENSIONS = ["Learning Rate", "Batch Size", "Dropout", "Weight Decay", "Val. Accuracy"]  # role: dimension_

# Data: replace this block with your own table, for example df = pd.read_csv("runs.csv")
# Synthetic hyperparameter search runs across three optimizers, each producing a
# final validation accuracy, a common ML tuning workflow.
LEARNING_RATE, BATCH_SIZE, DROPOUT, WEIGHT_DECAY, VAL_ACCURACY = DIMENSIONS
rng = np.random.default_rng(42)
n_per_optimizer = 30
configs = {
    "Adam": (0.0015, 0.5, [16, 32, 64, 128], [0.15, 0.35, 0.35, 0.15], 0.18, 0.08, 1.0e-4, 0.91, 0.025),
    "RMSprop": (0.005, 0.55, [32, 64, 128], [0.25, 0.5, 0.25], 0.24, 0.10, 3.0e-4, 0.85, 0.04),
    "SGD": (0.03, 0.6, [64, 128, 256], [0.3, 0.4, 0.3], 0.30, 0.12, 1.0e-3, 0.79, 0.05),
}
frames = []
for name, (lr_m, lr_s, batches, batch_p, do_m, do_s, wd_m, acc_m, acc_s) in configs.items():
    n = n_per_optimizer
    frames.append(
        pd.DataFrame(
            {
                OPTIMIZER: name,
                LEARNING_RATE: np.clip(rng.lognormal(np.log(lr_m), lr_s, n), 1.0e-4, 3.0e-1),
                BATCH_SIZE: rng.choice(batches, size=n, p=batch_p),
                DROPOUT: np.clip(rng.normal(do_m, do_s, n), 0.0, 0.6),
                WEIGHT_DECAY: np.clip(rng.lognormal(np.log(wd_m), 1.0, n), 1.0e-6, 1.0e-2),
                VAL_ACCURACY: np.clip(rng.normal(acc_m, acc_s, n), 0.5, 0.99),
            }
        )
    )
df = pd.concat(frames, ignore_index=True)

# Plot: reads only df and the constants above
# Order the predictor axes by correlation strength with the outcome (the last
# column) so adjacent axes are more likely to reveal a relationship.
outcome = DIMENSIONS[-1]
predictors = DIMENSIONS[:-1]
corr_to_outcome = df[predictors].corrwith(df[outcome]).abs()
dimensions = corr_to_outcome.sort_values(ascending=False).index.tolist() + [outcome]

# Min-max normalise every axis to 0..1 so no variable's units squeeze the others
spans = df[dimensions].max() - df[dimensions].min()
df_norm = (df[dimensions] - df[dimensions].min()) / spans
df_norm[OPTIMIZER] = df[OPTIMIZER]
df_norm["run"] = df.index
df_long = df_norm.melt(id_vars=[OPTIMIZER, "run"], value_vars=dimensions, var_name="dimension", value_name="value")
df_long["position"] = df_long["dimension"].map({d: i for i, d in enumerate(dimensions)})

optimizers = df[OPTIMIZER].unique().tolist()
palette = {opt: IMPRINT_PALETTE[i] for i, opt in enumerate(optimizers)}

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

for optimizer in optimizers:
    sns.lineplot(
        data=df_long[df_long[OPTIMIZER] == optimizer],
        x="position",
        y="value",
        units="run",
        estimator=None,
        color=palette[optimizer],
        alpha=0.4,
        linewidth=1.3,
        ax=ax,
        legend=False,
    )

# Vertical axis lines at each dimension
for i in range(len(dimensions)):
    ax.axvline(x=i, color=INK_SOFT, linewidth=1.0, alpha=0.4, zorder=0)

# Style
labels = [f"{col}\n({float(f'{df[col].min():.2g}'):g} – {float(f'{df[col].max():.2g}'):g})" for col in dimensions]
ax.set_xticks(range(len(dimensions)), labels, fontsize=9, color=INK_SOFT)
ax.tick_params(axis="y", labelsize=9, colors=INK_SOFT)

ax.set_xlabel("")
ax.set_ylabel("Normalized Value (0 = min, 1 = max)", fontsize=10, color=INK)
ax.set_title("parallel-basic · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.set_xlim(-0.3, len(dimensions) - 1 + 0.3)
ax.set_ylim(-0.05, 1.05)

ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)

legend_handles = [Line2D([0], [0], color=palette[opt], linewidth=2.2, label=opt) for opt in optimizers]
legend = ax.legend(
    handles=legend_handles,
    title=OPTIMIZER,
    title_fontsize=9,
    fontsize=9,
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
