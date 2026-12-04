"""anyplot.ai
dendrogram-basic: Basic Dendrogram
Library: seaborn 0.13.2 | Python 3.13.14
Quality: pending | Updated: 2026-06-18
"""

import os

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from scipy.cluster.hierarchy import dendrogram, linkage


# Theme tokens (Imprint palette, theme-adaptive chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint categorical palette — first series always #009E73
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
    },
)

# Constants
CUT_SHARE = 0.7  # branches merging below this share of the top merge distance take a cluster color
ABOVE = "above"  # branch group of the links that join the clusters

# Columns: set these to your table's column names
LABEL = "Sample"  # role: labels
SEPAL_LENGTH = "Sepal length (cm)"  # role: features
SEPAL_WIDTH = "Sepal width (cm)"  # role: extra
PETAL_LENGTH = "Petal length (cm)"  # role: extra
PETAL_WIDTH = "Petal width (cm)"  # role: extra
HEIGHT = "Ward linkage distance"  # role: linkage_matrix
POSITION = "Leaf position"  # role: extra
LINK = "Merge"  # role: extra
BRANCH = "Branch group"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("measurements.csv")
iris = sns.load_dataset("iris")
sampled = pd.concat([g.sample(10, random_state=42) for _, g in iris.groupby("species", sort=False)])
df = pd.DataFrame(sampled.iloc[:, :4].to_numpy(), columns=[SEPAL_LENGTH, SEPAL_WIDTH, PETAL_LENGTH, PETAL_WIDTH])
df.insert(0, LABEL, [f"{s.title()}-{i % 10 + 1}" for i, s in enumerate(sampled["species"])])

# Plot: reads only df and the constants above
merges = linkage(df.select_dtypes("number").to_numpy(), method="ward")
tree = dendrogram(merges, no_plot=True, color_threshold=CUT_SHARE * merges[:, 2].max(), above_threshold_color=ABOVE)

# One row per link vertex: seaborn draws each merge as its own polyline
links = pd.DataFrame(
    [
        (i, x, y, color)
        for i, (xs, ys, color) in enumerate(zip(tree["icoord"], tree["dcoord"], tree["color_list"], strict=True))
        for x, y in zip(xs, ys, strict=True)
    ],
    columns=[LINK, POSITION, HEIGHT, BRANCH],
)
clusters = [c for c in dict.fromkeys(links[BRANCH]) if c != ABOVE]
branch_colors = {c: IMPRINT_PALETTE[i] for i, c in enumerate(clusters)} | {ABOVE: INK_SOFT}

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
sns.lineplot(
    data=links,
    x=POSITION,
    y=HEIGHT,
    units=LINK,
    estimator=None,
    sort=False,
    hue=BRANCH,
    palette=branch_colors,
    linewidth=2.2,
    legend=False,
    ax=ax,
)

# Leaves sit at 5, 15, 25, ... in scipy's layout; their order comes from the tree
leaf_names = df[LABEL].iloc[tree["leaves"]]
ax.set_xticks([5 + 10 * i for i in range(len(leaf_names))], leaf_names, rotation=90, fontsize=8)
ax.set_xlim(0, 10 * len(leaf_names))
ax.set_ylim(0, None)
ax.set_xlabel("Iris sample (species-number)", fontsize=10)
ax.set_ylabel(HEIGHT, fontsize=10)
ax.tick_params(axis="y", labelsize=8)
sns.despine(ax=ax)
ax.set_title("dendrogram-basic · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
