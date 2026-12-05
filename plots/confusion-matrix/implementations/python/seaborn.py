""" anyplot.ai
confusion-matrix: Confusion Matrix Heatmap
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Sequential Imprint colormap for single-polarity count data
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_FIELDS)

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

# Columns: set these to your table's column names
TRUE_LABEL = "True Label"  # role: true_labels
PREDICTED_LABEL = "Predicted Label"  # role: predicted_labels

# Data: replace this block with your own table, one row per sample, for example df = pd.read_csv("predictions.csv")
# Plant disease classifier on leaf photos: five classes, strong diagonal, systematic rust/blight confusion.
# The test set is written as photos per (true, predicted) pair and expanded to one row per photo.
class_names = ["Healthy", "Leaf Rust", "Blight", "Mildew", "Mosaic Virus"]
photos_per_pair = [
    [184, 4, 3, 6, 2],  # Healthy: rarely flagged as diseased
    [7, 131, 21, 5, 3],  # Leaf Rust: often mistaken for Blight
    [5, 24, 118, 4, 6],  # Blight: mirror confusion with Rust
    [9, 6, 3, 142, 2],  # Mildew: occasionally read as Healthy
    [3, 2, 7, 3, 87],  # Mosaic Virus: rare class, fewest samples
]
df = pd.DataFrame(
    [
        (actual, predicted)
        for actual, row in zip(class_names, photos_per_pair, strict=True)
        for predicted, photos in zip(class_names, row, strict=True)
        for _ in range(photos)
    ],
    columns=[TRUE_LABEL, PREDICTED_LABEL],
)

# Plot
# A sample missing either label has no cell to count in
labelled = df.dropna(subset=[TRUE_LABEL, PREDICTED_LABEL])
# Classes in order of first appearance, true labels first, so both axes share one order
classes = pd.unique(pd.concat([labelled[TRUE_LABEL], labelled[PREDICTED_LABEL]]))
# Categorical columns with dropna=False keep a class that is never predicted (or never true) as a row and a
# column of zero counts, and order both axes by `classes` instead of alphabetically
matrix = pd.crosstab(
    pd.Categorical(labelled[TRUE_LABEL], categories=classes),
    pd.Categorical(labelled[PREDICTED_LABEL], categories=classes),
    rownames=[TRUE_LABEL],
    colnames=[PREDICTED_LABEL],
    dropna=False,
)

title = "confusion-matrix · python · seaborn · anyplot.ai"
title_fontsize = round(12 * min(1.0, 67 / len(title)))

fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

sns.heatmap(
    matrix.astype(float),
    annot=True,
    fmt=".0f",
    cmap=imprint_seq,
    square=True,
    linewidths=1.5,
    linecolor=PAGE_BG,
    cbar_kws={"shrink": 0.78, "pad": 0.03},
    annot_kws={"size": 11, "weight": "bold"},
    ax=ax,
)


cbar = ax.collections[0].colorbar
cbar.ax.tick_params(labelsize=9, colors=INK_SOFT)
cbar.ax.set_ylabel("Count", fontsize=10, labelpad=8, color=INK)
cbar.outline.set_edgecolor(INK_SOFT)

ax.set_xlabel(PREDICTED_LABEL, fontsize=11, labelpad=8, color=INK)
ax.set_ylabel(TRUE_LABEL, fontsize=11, labelpad=8, color=INK)
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", pad=14, color=INK)
ax.tick_params(axis="both", labelsize=9, colors=INK_SOFT)
plt.setp(ax.get_xticklabels(), rotation=30, ha="right", rotation_mode="anchor")
plt.setp(ax.get_yticklabels(), rotation=0)

fig.subplots_adjust(left=0.22, right=0.93, top=0.92, bottom=0.17)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
