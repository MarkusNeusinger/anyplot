"""anyplot.ai
biplot-pca: PCA Biplot with Scores and Loading Vectors
Library: seaborn 0.13.2 | Python 3.13.13
Quality: pending | Updated: 2026-05-17
"""

import os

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

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
FEATURES = [  # role: features
    "alcohol",
    "malic_acid",
    "ash",
    "alcalinity_of_ash",
    "magnesium",
    "total_phenols",
    "flavanoids",
    "nonflavanoid_phenols",
    "proanthocyanins",
    "color_intensity",
    "hue",
    "od280/od315_of_diluted_wines",
    "proline",
]
CULTIVAR = "Cultivar"  # role: labels

# Data: replace this block with your own table, for example df = pd.read_csv("wine.csv")
wine = load_wine()
df = pd.DataFrame(wine.data, columns=FEATURES)
df[CULTIVAR] = [f"Cultivar {'ABC'[k]}" for k in wine.target]

# Plot: reads only df and the constants above
# PCA of the standardized features via the eigendecomposition of their covariance matrix
df = df.dropna(subset=FEATURES).reset_index(drop=True)  # incomplete rows cannot be projected
X = df[FEATURES].to_numpy(dtype=float)
X_scaled = (X - X.mean(axis=0)) / X.std(axis=0)
eigenvalues, eigenvectors = np.linalg.eigh(np.cov(X_scaled.T))
order = np.argsort(eigenvalues)[::-1]
eigenvalues, eigenvectors = eigenvalues[order], eigenvectors[:, order]
loadings = eigenvectors[:, :2]
scores = X_scaled @ loadings
var_explained = eigenvalues[:2] / eigenvalues.sum() * 100
df["PC1"], df["PC2"] = scores[:, 0], scores[:, 1]

# One common factor brings the loadings to the size of the score cloud
loading_scale = np.abs(scores).max() * 1.0
tips = loadings * loading_scale
n_groups = df[CULTIVAR].nunique()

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

fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

sns.scatterplot(
    data=df,
    x="PC1",
    y="PC2",
    hue=CULTIVAR,
    palette=IMPRINT_PALETTE[:n_groups],
    s=38,
    alpha=0.75,
    edgecolor=PAGE_BG,
    linewidth=0.5,
    ax=ax,
)

limit = max(np.abs(scores).max(), np.abs(tips).max()) * 1.2

# Loading arrows from the origin, one per feature
for x_tip, y_tip in tips:
    ax.annotate(
        "",
        xy=(x_tip, y_tip),
        xytext=(0, 0),
        arrowprops={"arrowstyle": "->", "color": INK_SOFT, "lw": 1.1, "mutation_scale": 9},
    )

# Labels sit beside each tip on the side it points to; within a side they are
# spread vertically to a minimum gap, so every name stays readable at its own arrow
label_y = tips[:, 1].copy()
min_gap = 0.2 * limit / 4
for side in (tips[:, 0] > 0, tips[:, 0] <= 0):
    idx = np.where(side)[0][np.argsort(tips[side, 1])]
    for _ in range(50):
        for lo, hi in zip(idx[:-1], idx[1:], strict=True):
            short = min_gap - (label_y[hi] - label_y[lo])
            if short > 0:
                label_y[lo] -= short / 2
                label_y[hi] += short / 2
for name, (x_tip, y_tip), y_label in zip(FEATURES, tips, label_y, strict=True):
    right = x_tip > 0
    ax.annotate(
        name.replace("_", " "),
        xy=(x_tip, y_tip),
        xytext=(x_tip + (0.08 if right else -0.08), y_label),
        textcoords="data",
        fontsize=6.5,
        fontweight="bold",
        color=INK,
        ha="left" if right else "right",
        va="center",
    )

ax.axhline(0, color=INK_SOFT, linestyle="--", linewidth=0.6, alpha=0.3)
ax.axvline(0, color=INK_SOFT, linestyle="--", linewidth=0.6, alpha=0.3)

ax.set_xlabel(f"PC1 ({var_explained[0]:.1f}% of variance)", fontsize=10)
ax.set_ylabel(f"PC2 ({var_explained[1]:.1f}% of variance)", fontsize=10)
ax.set_title("Wine cultivars · biplot-pca · python · seaborn · anyplot.ai", fontsize=10, fontweight="medium")
ax.tick_params(axis="both", labelsize=8)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.yaxis.grid(True, alpha=0.10, linewidth=0.6, color=INK)

legend = ax.legend(title=CULTIVAR, fontsize=8, title_fontsize=9, loc="lower right")
legend.get_frame().set_alpha(0.95)

ax.set_xlim(-limit, limit)
ax.set_ylim(-limit, limit)
ax.set_aspect("equal")

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
