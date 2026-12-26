"""anyplot.ai
heatmap-clustered: Clustered Heatmap
Library: seaborn 0.13.2 | Python 3.14.11
Quality: pending | Updated: 2026-12-19
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Patch
from scipy.cluster.hierarchy import linkage


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint diverging cmap for z-scores; the annotation strips skip its two end hues
DIV_LOW, DIV_HIGH = "#4467A3", "#AE3030"
imprint_div = LinearSegmentedColormap.from_list("imprint_div", [DIV_LOW, PAGE_BG, DIV_HIGH])
MISSING = "#8C8B84"  # a neutral gray that is neither pole of the ramp nor the page
imprint_div.set_bad(MISSING)
ANNOTATION_COLORS = [c for c in IMPRINT_PALETTE if c not in (DIV_LOW, DIV_HIGH)]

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
        "grid.alpha": 0.15,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Columns: set these to your table's column names
GENE = "Genes"  # role: y
SAMPLE = "Samples"  # role: x
EXPRESSION = "Expression (z-score per gene)"  # role: value
GENE_GROUP = "Gene group"  # role: row_group
CONDITION = "Condition"  # role: extra

# Data: replace this block with your own long table, for example df = pd.read_csv("expr.csv")
rng = np.random.default_rng(42)
gene_groups = np.repeat(["Immune", "Metabolic", "Signaling"], [10, 10, 10])
sample_groups = np.repeat(["Control", "Treatment"], [10, 10])
# Sample profile of the treatment effect; one control sample responds like a treated one and the reverse
treatment_axis = np.where(sample_groups == "Treatment", 1.0, -1.0)
treatment_axis[[6, 13]] = [0.8, -0.7]
# Second axis: a batch pattern that the signaling genes follow
batch_axis = np.tile([1.0, 1.0, 0.0, -1.0, -1.0], 4)
# Gene loadings fall off inside a group so similarity is graded; two genes follow the other block's pattern
treatment_load = np.concatenate([np.linspace(1.0, 0.55, 10), np.linspace(-1.0, -0.55, 10), np.linspace(0.3, -0.3, 10)])
batch_load = np.concatenate([np.zeros(20), np.linspace(1.0, 0.5, 10)])
treatment_load[5], treatment_load[27] = -0.9, 0.9
noise = np.concatenate([np.linspace(0.4, 0.6, 10), np.linspace(0.4, 0.6, 10), np.linspace(0.45, 0.65, 10)])
expression = (
    np.outer(treatment_load, treatment_axis)
    + np.outer(batch_load, batch_axis)
    + rng.normal(0, 1, (30, 20)) * noise[:, None]
)
expression[12, 3] = np.nan  # one cell was not measured
# Standardize per gene over all samples: mean 0 and standard deviation 1 in every row
expression = (expression - np.nanmean(expression, axis=1, keepdims=True)) / np.nanstd(expression, axis=1, keepdims=True)
gene_labels = [
    *["IL6", "CXCL8", "TNF", "IL1B", "CCL2", "IFNG", "CD74", "STAT1", "IRF7", "ISG15"],
    *["PFKM", "HK2", "LDHA", "PKM", "GAPDH", "ENO1", "ALDOA", "CPT1A", "ACACA", "FASN"],
    *["MAPK1", "AKT1", "EGFR", "KRAS", "PIK3CA", "JUN", "FOS", "SRC", "MTOR", "NFKB1"],
]
sample_labels = [f"{'Ctrl' if s == 'Control' else 'Trt'}-{i % 10 + 1}" for i, s in enumerate(sample_groups)]
df = pd.DataFrame(
    {
        GENE: np.repeat(gene_labels, len(sample_labels)),
        SAMPLE: np.tile(sample_labels, len(gene_labels)),
        EXPRESSION: expression.ravel(),
        GENE_GROUP: np.repeat(gene_groups, len(sample_labels)),
        CONDITION: np.tile(sample_groups, len(gene_labels)),
    }
)

# Plot: reads only df and the constants above
matrix = df.pivot_table(index=GENE, columns=SAMPLE, values=EXPRESSION, sort=False, dropna=False)
limit = np.nanmax(np.abs(matrix.to_numpy()))

# Clustering order: missing cells are imputed with the row mean for the ordering only; the grid keeps them blank
filled = matrix.T.fillna(matrix.mean(axis=1)).T.fillna(0).to_numpy()
row_linkage = linkage(filled, method="ward", metric="euclidean")
col_linkage = linkage(filled.T, method="ward", metric="euclidean")

# Color strips: one hue per group, skipping the colormap's two end hues
row_colors = col_colors = None
legends = []
used = 0
for strip_title, key, labels in ((GENE_GROUP, GENE, matrix.index), (CONDITION, SAMPLE, matrix.columns)):
    if strip_title not in df:
        continue
    groups = df.drop_duplicates(key).set_index(key)[strip_title].reindex(labels)
    colors = dict(zip(pd.unique(groups), ANNOTATION_COLORS[used:], strict=False))
    used += len(colors)
    strip = groups.map(colors).rename("")
    legends.append((strip_title, [Patch(facecolor=c, edgecolor=INK_SOFT, label=g) for g, c in colors.items()]))
    if key == GENE:
        row_colors = strip
    else:
        col_colors = strip

g = sns.clustermap(
    matrix,
    row_linkage=row_linkage,
    col_linkage=col_linkage,
    cmap=imprint_div,
    center=0,
    vmin=-limit,
    vmax=limit,
    row_colors=row_colors,
    col_colors=col_colors,
    dendrogram_ratio=(0.14, 0.14),
    colors_ratio=0.025,
    cbar_pos=(0.02, 0.87, 0.02, 0.1),
    cbar_kws={"orientation": "horizontal", "ticks": [-2, -1, 0, 1, 2]},
    figsize=(6, 6),
    linewidths=0.3,
    linecolor=PAGE_BG,
    xticklabels=True,
    yticklabels=True,
    tree_kws={"linewidths": 0.5, "colors": INK_SOFT},
)
g.figure.subplots_adjust(left=0.02, right=0.88, top=0.9, bottom=0.17)
# The grid adjustment moves the colorbar too: place it after, clear of the column dendrogram
g.cax.set_position((0.03, 0.835, 0.15, 0.014))

# Style
g.ax_heatmap.set_xlabel(SAMPLE, fontsize=10, color=INK)
g.ax_heatmap.set_ylabel(GENE, fontsize=10, color=INK)
g.ax_heatmap.tick_params(axis="x", labelsize=7, rotation=90, colors=INK_SOFT, length=2)
g.ax_heatmap.tick_params(axis="y", labelsize=7, rotation=0, colors=INK_SOFT, length=2)
for strip_ax in (g.ax_row_colors, g.ax_col_colors):
    if strip_ax is not None:
        strip_ax.tick_params(labelsize=6, colors=INK_SOFT, length=0)
g.cax.set_title(EXPRESSION, fontsize=7.5, color=INK, loc="left", pad=4)
g.cax.tick_params(labelsize=8, colors=INK_SOFT, length=2)

g.figure.suptitle(
    "heatmap-clustered · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK, y=0.97
)

for i, (title, handles) in enumerate(legends):
    g.figure.legend(
        handles=handles,
        title=title,
        loc="lower left" if i == 0 else "lower right",
        bbox_to_anchor=(0.02, 0.005) if i == 0 else (0.98, 0.005),
        ncol=len(handles),
        fontsize=7,
        title_fontsize=8,
        frameon=False,
        handlelength=1.2,
        columnspacing=1.0,
    )

g.figure.legend(
    handles=[Patch(facecolor=MISSING, edgecolor=INK_SOFT, label="Missing value")],
    loc="lower center",
    bbox_to_anchor=(0.5, 0.005),
    fontsize=7,
    frameon=False,
    handlelength=1.2,
)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
