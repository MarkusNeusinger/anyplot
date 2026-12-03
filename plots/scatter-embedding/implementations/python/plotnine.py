""" anyplot.ai
scatter-embedding: t-SNE and UMAP Embedding Visualization
Library: plotnine 0.15.9 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-03
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    coord_fixed,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_label,
    geom_point,
    ggplot,
    labs,
    scale_color_manual,
    stat_ellipse,
    theme,
)
from sklearn.datasets import make_blobs
from sklearn.manifold import TSNE


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette (canonical order, first series always brand green)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
PERPLEXITY = 30  # t-SNE key parameter named in the subtitle

# Columns: set these to your table's column names
DIM_1 = "t-SNE Dimension 1"  # role: x
DIM_2 = "t-SNE Dimension 2"  # role: y
CLUSTER = "Cluster"  # role: label

# Data: replace this block with your own table, for example df = pd.read_csv("embedding.csv")
# (single-cell RNA-seq-style clustering scenario, bioinformatics application)
np.random.seed(42)
cell_types = ["T cells", "B cells", "Monocytes", "NK cells", "Dendritic cells", "Neutrophils"]
n_clusters = len(cell_types)
X, y = make_blobs(n_samples=1200, centers=n_clusters, cluster_std=1.2, random_state=42)

tsne = TSNE(n_components=2, perplexity=PERPLEXITY, random_state=42)
embedding = tsne.fit_transform(X)

df = pd.DataFrame(
    {
        DIM_1: embedding[:, 0],
        DIM_2: embedding[:, 1],
        CLUSTER: pd.Categorical([cell_types[i] for i in y], categories=cell_types),
    }
)

# Plot: reads only df and the constants above
groups = df[CLUSTER].dropna().unique().tolist()
centroids = df.groupby(CLUSTER, observed=True)[[DIM_1, DIM_2]].mean().reset_index()

anyplot_theme = theme(
    figure_size=(8, 4.5),
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG),
    panel_grid_major=element_line(color=INK, size=0.3, alpha=0.10),
    panel_grid_minor=element_blank(),
    panel_border=element_blank(),
    axis_line_x=element_line(color=INK_SOFT, size=0.8),
    axis_line_y=element_line(color=INK_SOFT, size=0.8),
    axis_title=element_text(color=INK, size=10),
    axis_text=element_blank(),
    axis_ticks=element_blank(),
    plot_title=element_text(color=INK, size=12),
    plot_subtitle=element_text(color=INK_SOFT, size=8),
    legend_background=element_rect(fill=ELEVATED_BG, color="none"),
    legend_text=element_text(color=INK_SOFT, size=8),
    legend_title=element_text(color=INK, size=9, margin={"b": 6, "l": 6}),
    legend_key=element_rect(fill=ELEVATED_BG, color="none"),
    legend_margin=10,
)

plot = (
    ggplot(df, aes(x=DIM_1, y=DIM_2, color=CLUSTER))
    + geom_point(size=1.6, alpha=0.7)
    + stat_ellipse(level=0.68, type="t", size=0.5, alpha=0.6, linetype="dashed", show_legend=False)
    + geom_label(
        data=centroids,
        mapping=aes(x=DIM_1, y=DIM_2, label=CLUSTER),
        inherit_aes=False,
        size=3.0,
        color=INK,
        fill=ELEVATED_BG,
        boxcolor=INK_SOFT,
        fontweight="bold",
        show_legend=False,
    )
    + scale_color_manual(values=IMPRINT_PALETTE, limits=groups)
    + coord_fixed(ratio=1)
    + labs(
        title="scatter-embedding · python · plotnine · anyplot.ai",
        subtitle=f"t-SNE (perplexity={PERPLEXITY}) · {len(df)} cells · {len(groups)} clusters",
        x=DIM_1,
        y=DIM_2,
    )
    + anyplot_theme
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in")
