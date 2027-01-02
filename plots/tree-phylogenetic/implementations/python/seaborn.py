""" anyplot.ai
tree-phylogenetic: Phylogenetic Tree Diagram
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 85/100 | Updated: 2027-01-02
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.patches import Patch
from scipy.cluster.hierarchy import dendrogram, linkage
from scipy.spatial.distance import squareform


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per clade in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
SPECIES = "Species"  # role: species_names
CLADE = "Clade"  # role: extra
PARTNER = "Compared with"  # role: extra
DISTANCE = "Age of last common ancestor (million years)"  # role: branch_lengths
AXIS_LABEL = "Time before present (million years ago)"  # role: extra
AGE = "Age (million years)"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("distances.csv")
# One row per pair of species: the age of their last common ancestor
species_order = [
    "Human",
    "Chimpanzee",
    "Gorilla",
    "Orangutan",
    "Gibbon",
    "Baboon",
    "Macaque",
    "Marmoset",
    "Tarsier",
    "Lemur",
]
# Age (million years) of the split between each species and the next one in the list above
split_ages = [6, 9, 14, 18, 29, 10, 43, 65, 73]
clade_of = {
    "Human": "Great Apes",
    "Chimpanzee": "Great Apes",
    "Gorilla": "Great Apes",
    "Orangutan": "Great Apes",
    "Gibbon": "Lesser Apes",
    "Baboon": "Old World Monkeys",
    "Macaque": "Old World Monkeys",
    "Marmoset": "New World Monkeys",
    "Tarsier": "Tarsiers",
    "Lemur": "Strepsirrhines",
}
clade_order = ["Great Apes", "Lesser Apes", "Old World Monkeys", "New World Monkeys", "Strepsirrhines", "Tarsiers"]
pairwise = np.array(
    [
        [max(split_ages[min(i, j) : max(i, j)], default=0) for j in range(len(species_order))]
        for i in range(len(species_order))
    ]
)
df = pd.DataFrame(
    {
        SPECIES: np.repeat(species_order, len(species_order)),
        CLADE: pd.Categorical(
            [clade_of[s] for s in np.repeat(species_order, len(species_order))], categories=clade_order
        ),
        PARTNER: species_order * len(species_order),
        DISTANCE: pairwise.ravel(),
    }
)

# Plot: reads only df and the constants above
species = list(df[SPECIES].unique())
matrix = df.pivot_table(index=SPECIES, columns=PARTNER, values=DISTANCE, sort=False).loc[species, species]
species_clade = df.drop_duplicates(SPECIES).set_index(SPECIES)[CLADE]
clades = list(species_clade.astype("category").cat.categories)
clade_color = {clade: IMPRINT_PALETTE[i] for i, clade in enumerate(clades)}
leaf_colors = [clade_color[species_clade[s]] for s in species]

# UPGMA tree from the pairwise distances
linkage_matrix = linkage(squareform(matrix.to_numpy(dtype=float), checks=False), method="average")

# A branch takes its clade's color when everything below it belongs to that clade, else the neutral ink
node_colors = list(leaf_colors)
for left, right, _, _ in linkage_matrix:
    left_color, right_color = node_colors[int(left)], node_colors[int(right)]
    node_colors.append(left_color if left_color == right_color else INK_SOFT)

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

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)

# The tree as branch segments, one polyline each: a link's two legs take their child's color, its crossbar the node's
leaf_order = dendrogram(linkage_matrix, no_plot=True)["leaves"]
node_y = {leaf: 5 + 10 * rank for rank, leaf in enumerate(leaf_order)}
node_age = dict.fromkeys(leaf_order, 0.0)
NEUTRAL = "Cross-clade"
lineage_of = {color: clade for clade, color in clade_color.items()} | {INK_SOFT: NEUTRAL}
rows = []
for node, (left, right, height, _) in enumerate(linkage_matrix, start=len(species)):
    left, right = int(left), int(right)
    node_y[node] = (node_y[left] + node_y[right]) / 2
    node_age[node] = height
    rows += [
        (f"{node}-bar", node_colors[node], height, node_y[left]),
        (f"{node}-bar", node_colors[node], height, node_y[right]),
    ]
    for child in (left, right):
        rows += [
            (f"{node}-{child}", node_colors[child], height, node_y[child]),
            (f"{node}-{child}", node_colors[child], node_age[child], node_y[child]),
        ]
branches = pd.DataFrame(rows, columns=["Branch", "Color", AGE, "Position"])
branches["Lineage"] = branches["Color"].map(lineage_of)

sns.lineplot(
    data=branches,
    x=AGE,
    y="Position",
    units="Branch",
    estimator=None,
    hue="Lineage",
    palette={**clade_color, NEUTRAL: INK_SOFT},
    sort=False,
    linewidth=1.8,
    solid_capstyle="butt",
    legend=False,
    ax=ax,
)
ax.invert_xaxis()
ax.set_ylim(len(species) * 10, 0)
ax.set_yticks([node_y[leaf] for leaf in leaf_order], [species[leaf] for leaf in leaf_order])
ax.yaxis.tick_right()
ax.tick_params(axis="y", length=0, labelsize=10)

# Style
ax.set_xlabel(AXIS_LABEL, fontsize=10, fontweight="bold", color=INK)
ax.set_ylabel("")
ax.set_title("tree-phylogenetic · python · seaborn · anyplot.ai", fontsize=12, fontweight="bold", pad=10, color=INK)
ax.tick_params(axis="x", labelsize=8, colors=INK_SOFT)
ax.grid(axis="x", alpha=0.15, linestyle="-", linewidth=0.5, color=INK_SOFT)
ax.grid(axis="y", visible=False)
ax.set_axisbelow(True)

# Tip labels take their clade's color
for label in ax.get_yticklabels():
    label.set_color(clade_color[species_clade[label.get_text()]])
    label.set_fontweight("bold")

ax.legend(
    handles=[Patch(facecolor=clade_color[clade], edgecolor="none", label=clade) for clade in clades],
    loc="lower left",
    fontsize=8,
    title=CLADE,
    title_fontsize=9,
    framealpha=0.9,
    facecolor=ELEVATED_BG,
    edgecolor=INK_SOFT,
)

sns.despine(ax=ax, top=True, right=True, left=True)
fig.subplots_adjust(left=0.12, right=0.84, top=0.9, bottom=0.14)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
