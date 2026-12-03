""" anyplot.ai
biplot-pca: PCA Biplot with Scores and Loading Vectors
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 80/100 | Updated: 2026-12-03
"""

import os
import textwrap

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.datasets import load_wine


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
CULTIVAR = "Cultivar"  # role: labels
FEATURES = [  # role: feature_
    "alcohol",
    "malic acid",
    "ash",
    "alcalinity of ash",
    "magnesium",
    "total phenols",
    "flavanoids",
    "nonflavanoid phenols",
    "proanthocyanins",
    "color intensity",
    "hue",
    "od280/od315 of diluted wines",
    "proline",
]

# Data: replace this block with your own table, for example df = pd.read_csv("measurements.csv")
wine = load_wine()
df = pd.DataFrame(wine.data, columns=FEATURES)
df[CULTIVAR] = [f"Cultivar {t + 1}" for t in wine.target]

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

# PCA on standardized features: eigendecomposition of the correlation matrix
X = df[FEATURES].to_numpy(dtype=float)
X_scaled = (X - np.nanmean(X, axis=0)) / np.nanstd(X, axis=0)
eigenvalues, eigenvectors = np.linalg.eigh(np.cov(np.nan_to_num(X_scaled).T))
order = np.argsort(eigenvalues)[::-1]
eigenvalues = eigenvalues[order]
loadings = eigenvectors[:, order[:2]]
scores = np.nan_to_num(X_scaled) @ loadings
var_explained = eigenvalues[:2] / eigenvalues.sum() * 100

score_df = pd.DataFrame({"PC1": scores[:, 0], "PC2": scores[:, 1], CULTIVAR: df[CULTIVAR]})

# One common factor lifts every loading arrow into the range of the scores
loading_scale = np.abs(scores).max() * 0.9
tips = loadings * loading_scale
limit = max(np.abs(scores).max(), np.abs(tips).max() * 1.3) * 1.08

fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

n_groups = score_df[CULTIVAR].nunique()
sns.scatterplot(
    data=score_df,
    x="PC1",
    y="PC2",
    hue=CULTIVAR,
    palette=IMPRINT_PALETTE[:n_groups],
    s=38,
    alpha=0.75,
    edgecolor=PAGE_BG,
    linewidth=0.4,
    ax=ax,
)

# Loading arrows with the variable name at each tip
labels = []
for (x_tip, y_tip), name in zip(tips, FEATURES, strict=True):
    ax.annotate(
        "",
        xy=(x_tip, y_tip),
        xytext=(0, 0),
        arrowprops={"arrowstyle": "->", "color": INK_SOFT, "lw": 1.1, "mutation_scale": 9},
    )
    unit_x, unit_y = x_tip / np.hypot(x_tip, y_tip), y_tip / np.hypot(x_tip, y_tip)
    label = ax.annotate(
        textwrap.fill(name, width=17),
        xy=(x_tip, y_tip),
        xytext=(4 * unit_x, 4 * unit_y),
        textcoords="offset points",
        fontsize=8,
        fontweight="bold",
        color=INK,
        ha="left" if unit_x > 0.3 else "right" if unit_x < -0.3 else "center",
        va="bottom" if unit_y > 0.5 else "top" if unit_y < -0.5 else "center",
        bbox={
            "boxstyle": "round,pad=0.2",
            "facecolor": ELEVATED_BG,
            "alpha": 0.85,
            "edgecolor": INK_SOFT,
            "linewidth": 0.4,
        },
    )
    labels.append(label)

ax.axhline(0, color=INK_SOFT, linestyle="--", linewidth=0.6, alpha=0.4)
ax.axvline(0, color=INK_SOFT, linestyle="--", linewidth=0.6, alpha=0.4)

# Style
ax.set_xlabel(f"PC1 ({var_explained[0]:.1f}% of variance)", fontsize=10)
ax.set_ylabel(f"PC2 ({var_explained[1]:.1f}% of variance)", fontsize=10)
ax.set_title("biplot-pca · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.tick_params(axis="both", labelsize=8)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.grid(True, alpha=0.10, linewidth=0.5, color=INK)
ax.set_xlim(-limit, limit)
ax.set_ylim(-limit, limit)
ax.set_aspect("equal")

legend = ax.legend(title=CULTIVAR, fontsize=8, title_fontsize=9, loc="lower right")
legend.get_frame().set_alpha(0.95)

plt.tight_layout()

# Space the name plates apart: only the labels move, never the data marks
fig.canvas.draw()
for i, label in enumerate(labels):
    direction = None
    for _ in range(120):
        box = label.get_bbox_patch().get_window_extent()
        clash = [o for o in labels[:i] if box.overlaps(o.get_bbox_patch().get_window_extent())]
        if not clash:
            break
        if direction is None:
            other = clash[0].get_bbox_patch().get_window_extent()
            direction = 1 if (box.y0 + box.y1) >= (other.y0 + other.y1) else -1
        dx, dy_old = label.xyann
        label.xyann = (dx, dy_old + direction * 1.5)
        fig.canvas.draw()

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
