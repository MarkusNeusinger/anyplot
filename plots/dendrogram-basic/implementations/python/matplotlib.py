"""anyplot.ai
dendrogram-basic: Basic Dendrogram
Library: matplotlib 3.11.0 | Python 3.13.14
Quality: pending | Updated: 2026-06-18
"""

import os
import sys


# Prevent this file (matplotlib.py) from shadowing the installed matplotlib package
_here = os.path.dirname(os.path.realpath(__file__))
sys.path = [p for p in sys.path if os.path.realpath(p) != _here]
os.chdir(_here)

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.collections import LineCollection
from scipy.cluster.hierarchy import dendrogram, linkage, set_link_color_palette


# Theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — categorical, first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: the axis title of the items (the row labels of the feature table are its index)
LABELS = "Iris Sample"  # role: labels

# Data: replace this block with your own table, for example df = pd.read_csv("iris.csv", index_col=0)
np.random.seed(42)
species = [
    ("Setosa", [5.0, 3.4, 1.5, 0.3], [0.3, 0.3, 0.2, 0.1]),
    ("Versicolor", [5.9, 2.8, 4.3, 1.3], [0.4, 0.3, 0.4, 0.2]),
    ("Virginica", [6.6, 3.0, 5.5, 2.0], [0.5, 0.3, 0.5, 0.3]),
]
samples_per_species = 5
labels = []
rows = []
for name, means, spreads in species:
    for i in range(samples_per_species):
        labels.append(f"{name}-{i + 1}")
        rows.append([m + np.random.randn() * sd for m, sd in zip(means, spreads, strict=True)])
df = pd.DataFrame(
    rows, index=labels, columns=["Sepal length (cm)", "Sepal width (cm)", "Petal length (cm)", "Petal width (cm)"]
)

# Plot
linkage_matrix = linkage(df.to_numpy(), method="ward")

# Canvas — landscape 3200×1800 (figsize=(8, 4.5) × dpi=400)
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Imprint palette cluster colors for 3 species clusters
set_link_color_palette(IMPRINT_PALETTE)

# Color threshold splits the tree into 3 clusters
sorted_distances = sorted(linkage_matrix[:, 2])
color_threshold = (sorted_distances[-2] + sorted_distances[-3]) / 2

dendrogram(
    linkage_matrix,
    labels=list(df.index),
    ax=ax,
    leaf_rotation=45,
    leaf_font_size=8,
    above_threshold_color=INK_SOFT,
    color_threshold=color_threshold,
)

# Thicker lines for readability at high resolution
for child in ax.get_children():
    if isinstance(child, LineCollection):
        child.set_linewidths(2.5)
        child.set_capstyle("round")
        child.set_joinstyle("round")

title = "Iris Flower Clustering · dendrogram-basic · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", pad=12, color=INK)

ax.set_xlabel(LABELS, fontsize=10, labelpad=8, color=INK)
ax.set_ylabel("Ward Linkage Distance", fontsize=10, labelpad=8, color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)

ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.spines["left"].set_linewidth(0.6)
ax.spines["left"].set_color(INK_SOFT)
ax.spines["bottom"].set_linewidth(0.6)
ax.spines["bottom"].set_color(INK_SOFT)

ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)
ax.set_axisbelow(True)

fig.subplots_adjust(left=0.10, right=0.97, top=0.90, bottom=0.22)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
