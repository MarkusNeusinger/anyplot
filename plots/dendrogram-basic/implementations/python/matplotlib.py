""" anyplot.ai
dendrogram-basic: Basic Dendrogram
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 86/100 | Updated: 2027-01-02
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

# Columns: set these to your table's column names
LABELS = "Iris Sample"  # role: labels
FEATURES = ["Sepal length (cm)", "Sepal width (cm)", "Petal length (cm)", "Petal width (cm)"]  # role: feature_

# Data: replace this block with your own table, for example df = pd.read_csv("iris.csv")
# Rows 1-5, 51-55 and 101-105 of the published Iris dataset (Fisher, 1936)
iris_rows = [
    ("Setosa-1", 5.1, 3.5, 1.4, 0.2),
    ("Setosa-2", 4.9, 3.0, 1.4, 0.2),
    ("Setosa-3", 4.7, 3.2, 1.3, 0.2),
    ("Setosa-4", 4.6, 3.1, 1.5, 0.2),
    ("Setosa-5", 5.0, 3.6, 1.4, 0.2),
    ("Versicolor-1", 7.0, 3.2, 4.7, 1.4),
    ("Versicolor-2", 6.4, 3.2, 4.5, 1.5),
    ("Versicolor-3", 6.9, 3.1, 4.9, 1.5),
    ("Versicolor-4", 5.5, 2.3, 4.0, 1.3),
    ("Versicolor-5", 6.5, 2.8, 4.6, 1.5),
    ("Virginica-1", 6.3, 3.3, 6.0, 2.5),
    ("Virginica-2", 5.8, 2.7, 5.1, 1.9),
    ("Virginica-3", 7.1, 3.0, 5.9, 2.1),
    ("Virginica-4", 6.3, 2.9, 5.6, 1.8),
    ("Virginica-5", 6.5, 3.0, 5.8, 2.2),
]
df = pd.DataFrame(iris_rows, columns=[LABELS, *FEATURES])

# Plot
# Items with a missing measurement are left out; the features share one unit (cm), so no standardizing
items = df.dropna(subset=FEATURES)
linkage_matrix = linkage(items[FEATURES].to_numpy(), method="ward")

# Canvas — landscape 3200×1800 (figsize=(8, 4.5) × dpi=400)
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Imprint palette cluster colors for 3 species clusters
set_link_color_palette(IMPRINT_PALETTE)

# Color threshold splits the tree into 3 clusters
cut_gap = np.sort(linkage_matrix[:, 2])[-3:-1]
color_threshold = cut_gap.mean() if len(cut_gap) else 0

dendrogram(
    linkage_matrix,
    labels=items[LABELS].astype(str).tolist(),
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
