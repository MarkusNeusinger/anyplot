"""anyplot.ai
dendrogram-radial: Radial Dendrogram
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from scipy.cluster.hierarchy import dendrogram, fcluster, linkage


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per cluster in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
LABELS = "labels"  # role: labels
CLUSTERS = "clusters"  # role: clusters
FEATURE = "feature_"  # role: feature_

# Data: replace this block with your own table, for example df = pd.read_csv("species_traits.csv")
# One row per leaf: morphological trait measurements for 50 plant species across 5 families
np.random.seed(42)
families = ["Asteraceae", "Rosaceae", "Fabaceae", "Poaceae", "Lamiaceae"]
prefixes = ["As", "Ro", "Fa", "Po", "La"]
species_per_family = 10
n_traits = 12
family_centers = np.random.randn(len(families), n_traits) * 2.5
measurements = np.vstack(
    [family_centers[f] + np.random.randn(species_per_family, n_traits) * 0.5 for f in range(len(families))]
)
df = pd.DataFrame(measurements, columns=[f"{FEATURE}{i + 1}" for i in range(n_traits)])
df.insert(0, CLUSTERS, np.repeat(families, species_per_family))
df.insert(0, LABELS, [f"{prefixes[i // species_per_family]}{i % species_per_family + 1:02d}" for i in range(len(df))])

# Plot: reads only df and the constants above
# Every numeric column is a feature (feature_1 ... feature_n)
feature_cols = df.select_dtypes("number").columns.tolist()
# A leaf with a missing measurement is left out, never filled with zero
df = df.dropna(subset=feature_cols).reset_index(drop=True)
n_leaves = len(df)
k_clusters = df[CLUSTERS].nunique()

# Standardize each feature (z-scores) so no single unit dominates the distances
features = df[feature_cols].to_numpy(dtype=float)
features = (features - features.mean(axis=0)) / features.std(axis=0)

# Hierarchical clustering (Ward linkage) on the trait measurements
Z = linkage(features, method="ward")
cluster_labels = fcluster(Z, k_clusters, criterion="maxclust")

# A cluster takes the name of the family most of its leaves belong to
cluster_names = {c: df.loc[cluster_labels == c, CLUSTERS].mode().iloc[0] for c in range(1, k_clusters + 1)}

# Subtree cluster membership for branch coloring (-1 = merge across clusters)
node_cluster = {i: cluster_labels[i] for i in range(n_leaves)}
for i, (left, right) in enumerate(Z[:, :2].astype(int)):
    lc, rc = node_cluster[left], node_cluster[right]
    node_cluster[n_leaves + i] = lc if lc == rc else -1


def link_color_func(node_id):
    c = node_cluster[node_id]
    return IMPRINT_PALETTE[c - 1] if c != -1 else INK_SOFT


dendro = dendrogram(Z, no_plot=True, link_color_func=link_color_func)
icoord = np.array(dendro["icoord"])
dcoord = np.array(dendro["dcoord"])
link_colors = dendro["color_list"]
leaves = dendro["leaves"]
leaf_colors = [IMPRINT_PALETTE[cluster_labels[leaf] - 1] for leaf in leaves]

# Polar geometry: angle from leaf order, radius linear in merge distance (root padded off the center)
x_max = n_leaves * 10.0
outer_r = 1.0
inner_r = 0.18
theta = icoord / x_max * 2 * np.pi
radius = inner_r + (outer_r - inner_r) * (1.0 - dcoord / dcoord.max())

fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
ax.set_aspect("equal")

# Branches: radial arm, arc at the merge radius, radial arm
lw = 1.5
for t, r, color in zip(theta, radius, link_colors, strict=True):
    ax.plot(r[:2] * np.cos(t[:2]), r[:2] * np.sin(t[:2]), color=color, linewidth=lw, solid_capstyle="round")
    arc = np.linspace(t[1], t[2], 80)
    ax.plot(r[1] * np.cos(arc), r[1] * np.sin(arc), color=color, linewidth=lw)
    ax.plot(r[2:] * np.cos(t[2:]), r[2:] * np.sin(t[2:]), color=color, linewidth=lw, solid_capstyle="round")

# Leaf markers and rim labels
leaf_theta = (5.0 + np.arange(n_leaves) * 10.0) / x_max * 2 * np.pi
ax.scatter(outer_r * np.cos(leaf_theta), outer_r * np.sin(leaf_theta), color=leaf_colors, s=22, zorder=5, linewidths=0)
label_r = outer_r + 0.05
for j, th in enumerate(leaf_theta):
    # Flip labels on the left half so they read outward and upright
    on_right = np.cos(th) >= 0
    ax.text(
        label_r * np.cos(th),
        label_r * np.sin(th),
        df[LABELS].iloc[leaves[j]],
        fontsize=8,
        color=INK_SOFT,
        rotation=np.degrees(th) - (0 if on_right else 180),
        rotation_mode="anchor",
        ha="left" if on_right else "right",
        va="center",
    )

# Style
ax.set_xlim(-1.3, 1.3)
ax.set_ylim(-1.3, 1.3)
ax.axis("off")
fig.subplots_adjust(left=0, right=1, top=0.93, bottom=0.07)
fig.suptitle(
    "dendrogram-radial · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK, y=0.975
)

# Legend: one glyph per cluster, named after the family its leaves belong to
legend_elements = [
    Line2D(
        [0],
        [0],
        marker="o",
        linestyle="None",
        markerfacecolor=IMPRINT_PALETTE[c - 1],
        markeredgewidth=0,
        markersize=7,
        label=cluster_names[c],
    )
    for c in range(1, k_clusters + 1)
]
leg = fig.legend(
    handles=legend_elements,
    title=CLUSTERS.capitalize(),
    loc="lower center",
    bbox_to_anchor=(0.5, 0.005),
    ncol=k_clusters,
    fontsize=8,
    title_fontsize=8,
    frameon=True,
    handletextpad=0.3,
    columnspacing=1.2,
)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)
leg.get_title().set_color(INK_SOFT)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
