"""anyplot.ai
scatter-embedding: t-SNE and UMAP Embedding Visualization
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.datasets import make_blobs
from sklearn.manifold import TSNE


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
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Constants
SEMANTIC = {"Churn Risk": IMPRINT_PALETTE[4]}  # semantic exception: red marks the risk segment

# Columns: set these to your table's column names
TSNE_1 = "t-SNE 1"  # role: x
TSNE_2 = "t-SNE 2"  # role: y
SEGMENT = "Segment"  # role: label

# Data: replace this block with your own table, for example df = pd.read_csv("embedding.csv")
# Synthetic customer behavioral feature vectors (purchase frequency, order value, session
# depth, email engagement, support load, tenure, ...), reduced to 2D via t-SNE to surface
# latent segment structure, mirroring a clustering-QC workflow.
np.random.seed(42)
segment_names = [
    "Power Users",
    "Loyal Subscribers",
    "Occasional Buyers",
    "New Signups",
    "Cart Abandoners",
    "Churn Risk",
]
X, y = make_blobs(n_samples=1500, n_features=32, centers=len(segment_names), cluster_std=8.0, random_state=42)
X_embedded = TSNE(n_components=2, perplexity=30, random_state=42, max_iter=1000).fit_transform(X)
df = pd.DataFrame(
    {
        TSNE_1: X_embedded[:, 0],
        TSNE_2: X_embedded[:, 1],
        SEGMENT: pd.Categorical([segment_names[i] for i in y], categories=segment_names),
    }
)

# Plot
segments = list(df[SEGMENT].astype("category").cat.categories)
pool = iter(c for c in IMPRINT_PALETTE if c not in SEMANTIC.values())
segment_colors = {name: SEMANTIC.get(name) or next(pool) for name in segments}

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

sns.scatterplot(
    data=df,
    x=TSNE_1,
    y=TSNE_2,
    hue=SEGMENT,
    hue_order=segments,
    palette=segment_colors,
    alpha=0.5,
    s=45,
    edgecolors=PAGE_BG,
    linewidth=0.3,
    ax=ax,
)

# Pad the data range so centroid labels near the edges (e.g. the rightmost
# cluster) never reach the legend placed just outside the axes, and the
# leftmost cluster's label clears the left spine
ax.margins(x=0.10, y=0.07)

# Annotate segment centroids
for name, group in df.groupby(SEGMENT, sort=False):
    cx = group[TSNE_1].mean()
    cy = group[TSNE_2].mean()
    ax.text(
        cx,
        cy,
        name,
        fontsize=10,
        fontweight="semibold",
        color=segment_colors[name],
        ha="center",
        va="center",
        bbox={
            "boxstyle": "round,pad=0.3",
            "facecolor": ELEVATED_BG,
            "edgecolor": segment_colors[name],
            "alpha": 0.9,
            "linewidth": 1.2,
        },
    )

# Axes — no tick labels (embedding coordinates are not interpretable)
ax.set_xlabel(TSNE_1, fontsize=11, color=INK)
ax.set_ylabel(TSNE_2, fontsize=11, color=INK)
ax.set_xticks([])
ax.set_yticks([])

# Spines
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.spines["left"].set_color(INK_SOFT)
ax.spines["bottom"].set_color(INK_SOFT)

# Legend — placed outside the axes so it never overlaps a cluster (t-SNE
# layout is data-dependent and any in-plot corner risks landing on a cluster)
sns.move_legend(ax, "center left", bbox_to_anchor=(1.02, 0.5))
legend = ax.get_legend()
legend.set_title(SEGMENT, prop={"size": 11, "weight": "medium"})
legend.get_title().set_color(INK)
for text in legend.get_texts():
    text.set_fontsize(10)
    text.set_color(INK)
legend.get_frame().set_facecolor(ELEVATED_BG)
legend.get_frame().set_edgecolor(INK_SOFT)

# Title block
fig.suptitle("scatter-embedding · python · seaborn · anyplot.ai", fontsize=13, fontweight="medium", color=INK, y=0.98)
fig.text(
    0.5,
    0.925,
    f"t-SNE (perplexity=30)  ·  {len(df)} customers  ·  {len(segments)} behavioral segments  ·  clustering QC",
    fontsize=10,
    ha="center",
    va="top",
    color=INK_SOFT,
)

fig.subplots_adjust(left=0.05, right=0.72, top=0.87, bottom=0.09)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
