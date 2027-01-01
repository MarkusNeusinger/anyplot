"""anyplot.ai
biplot-pca: PCA Biplot with Scores and Loading Vectors
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os
import textwrap

import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.datasets import load_wine
from sklearn.decomposition import PCA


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
# Seven of the columns become arrows; two names are set above / above-left of their tips
SHOWN = [FEATURES[i] for i in (0, 1, 3, 6, 9, 10, 12)]
ABOVE, ABOVE_LEFT = SHOWN[6], SHOWN[1]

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

# PCA on the standardized features drawn as arrows
X = df[SHOWN].to_numpy(dtype=float)
X_scaled = np.nan_to_num((X - np.nanmean(X, axis=0)) / np.nanstd(X, axis=0))
pca = PCA(n_components=2).fit(X_scaled)
loadings = pca.components_.T
scores = pca.transform(X_scaled)
var_explained = pca.explained_variance_ratio_ * 100

score_df = pd.DataFrame({"PC1": scores[:, 0], "PC2": scores[:, 1], CULTIVAR: df[CULTIVAR]})

# One common factor lifts every loading arrow into the range of the scores
loading_scale = np.abs(scores).max() * 0.98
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
for (x_tip, y_tip), name in zip(tips, SHOWN, strict=True):
    ax.annotate(
        "",
        xy=(x_tip, y_tip),
        xytext=(0, 0),
        arrowprops={"arrowstyle": "->", "color": INK_SOFT, "lw": 1.1, "mutation_scale": 9},
    )
    label = ax.annotate(
        textwrap.fill(name, width=17),
        xy=(x_tip, y_tip),
        xytext=(0, 0),
        textcoords="offset points",
        fontsize=8,
        fontweight="bold",
        color=INK,
        path_effects=[pe.withStroke(linewidth=3, foreground=PAGE_BG)],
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

# Place each name at its own tip, clear of score points, other names and other tips (labels move, marks never)
fig.canvas.draw()
renderer = fig.canvas.get_renderer()
px_per_pt = fig.dpi / 72
point_px = ax.transData.transform(scores)
tip_px = ax.transData.transform(tips)
clear_px = (np.sqrt(38 / np.pi) + 2) * px_per_pt  # marker radius plus the name's halo
unit = tips / np.hypot(tips[:, 0], tips[:, 1])[:, None]
placed = []
for i, label in enumerate(labels):
    ux, uy = unit[i]
    # (ha, va, direction) candidates: radial first, then the sides, growing distance
    base = [(ux, uy), (0, 1), (-1, 0), (1, 0), (0, -1), (-1, 1), (1, 1), (-1, -1), (1, -1)]
    if SHOWN[i] == ABOVE:
        base = [(0, 1)]  # directly above its tip
    elif SHOWN[i] == ABOVE_LEFT:
        base = [(-1, 1), (-1, 2), (-2, 1), (-1, 3), (-3, 1)]  # above and left of its tip
    best, best_cost = None, np.inf
    for dist in range(3, 41, 1):
        for dx, dy in base:
            norm = np.hypot(dx, dy)
            dx, dy = dx / norm, dy / norm
            label.set_horizontalalignment("left" if dx > 0.3 else "right" if dx < -0.3 else "center")
            label.set_verticalalignment("bottom" if dy > 0.3 else "top" if dy < -0.3 else "center")
            label.xyann = (dist * dx, dist * dy)
            box = label.get_window_extent(renderer)
            hit = (
                (point_px[:, 0] > box.x0 - clear_px)
                & (point_px[:, 0] < box.x1 + clear_px)
                & (point_px[:, 1] > box.y0 - clear_px)
                & (point_px[:, 1] < box.y1 + clear_px)
            ).sum()
            gap = np.hypot(
                np.maximum(np.maximum(box.x0 - tip_px[:, 0], tip_px[:, 0] - box.x1), 0),
                np.maximum(np.maximum(box.y0 - tip_px[:, 1], tip_px[:, 1] - box.y1), 0),
            )
            own_nearest = gap[i] <= gap.min() + 1e-6
            clash = any(box.overlaps(o) for o in placed)
            cost = hit * 100 + (not own_nearest) * 100 + clash * 100 + dist
            if cost < best_cost:
                best, best_cost = (dist, dx, dy), cost
    dist, dx, dy = best
    label.set_horizontalalignment("left" if dx > 0.3 else "right" if dx < -0.3 else "center")
    label.set_verticalalignment("bottom" if dy > 0.3 else "top" if dy < -0.3 else "center")
    label.xyann = (dist * dx, dist * dy)
    placed.append(label.get_window_extent(renderer))

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
