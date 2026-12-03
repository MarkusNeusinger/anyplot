""" anyplot.ai
scatter-embedding: t-SNE and UMAP Embedding Visualization
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 84/100 | Updated: 2026-12-03
"""

import os
import sys


sys.path.pop(0)
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.datasets import make_blobs
from sklearn.manifold import TSNE


# Theme
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Marker shapes give a redundant, colour-independent encoding per group (Imprint palette
# sits at the CVD discrimination floor with 7 series); the cycle repeats for more groups.
MARKERS = ["o", "s", "^", "D", "v", "P", "X"]

# Columns: set these to your table's column names
X_COL = "t-SNE 1"  # role: x
Y_COL = "t-SNE 2"  # role: y
TOPIC = "Topic"  # role: label

# Data: replace this block with your own table, for example df = pd.read_csv("embedding.csv")
# 1050 document embeddings (150 per topic) in 50-dimensional space; cluster_std=3.3 leaves
# some boundary overlap between neighboring topics
np.random.seed(42)
topic_names = ["Finance", "Healthcare", "Technology", "Sports", "Politics", "Science", "Entertainment"]
X_high, cluster_ids = make_blobs(n_samples=1050, n_features=50, centers=7, cluster_std=3.3, random_state=42)
X_2d = TSNE(n_components=2, perplexity=30, random_state=42).fit_transform(X_high)
df = pd.DataFrame({X_COL: X_2d[:, 0], Y_COL: X_2d[:, 1], TOPIC: [topic_names[c] for c in cluster_ids]})
df = df.iloc[np.argsort(cluster_ids, kind="stable")].reset_index(drop=True)  # topics in their listed order

# Plot: reads only df and the constants above
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

groups = list(df.groupby(TOPIC, sort=False))
for i, (label, rows) in enumerate(groups):
    ax.scatter(
        rows[X_COL],
        rows[Y_COL],
        c=IMPRINT_PALETTE[i],
        s=90,
        alpha=0.65,
        edgecolors="none",
        marker=MARKERS[i % len(MARKERS)],
        label=label,
    )

# Centroid annotations
for label, rows in groups:
    txt = ax.text(
        rows[X_COL].mean(),
        rows[Y_COL].mean(),
        label,
        fontsize=9,
        fontweight="bold",
        color=INK,
        ha="center",
        va="center",
        bbox={
            "facecolor": ELEVATED_BG,
            "edgecolor": INK_SOFT,
            "alpha": 0.85,
            "boxstyle": "round,pad=0.3",
            "linewidth": 0.8,
        },
    )
    # PathEffects halo keeps the bold label crisp against the box even where
    # dense, overlapping markers sit directly beneath the centroid text
    txt.set_path_effects([pe.withStroke(linewidth=2, foreground=ELEVATED_BG)])

# Outlier callout: in the cluster whose centroid is nearest the overall center, the point
# farthest from that centroid
coords = df[[X_COL, Y_COL]]
centroids = coords.groupby(df[TOPIC], sort=False).mean()
central = (centroids - coords.mean()).pow(2).sum(axis=1).idxmin()
members = coords[df[TOPIC] == central]
dist_to_centroid = np.hypot(*(members - centroids.loc[central]).to_numpy().T)
outlier = members.iloc[int(np.argmax(dist_to_centroid))]
ax.annotate(
    "farthest from centroid",
    xy=(outlier[X_COL], outlier[Y_COL]),
    xytext=(18, -16),
    textcoords="offset points",
    fontsize=8,
    color=INK_MUTED,
    arrowprops={"arrowstyle": "->", "color": INK_MUTED, "linewidth": 1},
)

# Style
ax.set_xlabel(X_COL, fontsize=10, color=INK)
ax.set_ylabel(Y_COL, fontsize=10, color=INK)
ax.set_title(
    "Document Topic Embeddings · scatter-embedding · python · matplotlib · anyplot.ai",
    fontsize=10,
    fontweight="medium",
    color=INK,
)
ax.tick_params(axis="both", length=0, colors=INK_SOFT, labelbottom=False, labelleft=False)
ax.grid(True, alpha=0.15, color=INK, linewidth=0.8)

ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)

# Legend
leg = ax.legend(fontsize=8, loc="lower right", framealpha=0.9, title=TOPIC, title_fontsize=9)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)
leg.get_title().set_color(INK_SOFT)

# Algorithm subtitle
fig.text(
    0.5,
    0.01,
    "t-SNE (perplexity=30)  ·  50-dimensional document embeddings  ·  7 topic clusters",
    ha="center",
    va="bottom",
    fontsize=8,
    color=INK_MUTED,
)

plt.tight_layout(rect=[0, 0.04, 1, 1])
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
