"""anyplot.ai
scatter-embedding: t-SNE and UMAP Embedding Visualization
Library: plotly 6.9.0 | Python 3.13.14
Quality: pending | Updated: 2026-08-11
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from sklearn.datasets import make_blobs
from sklearn.manifold import TSNE


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.10)" if THEME == "light" else "rgba(240,239,232,0.10)"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
PERPLEXITY = 30  # t-SNE key parameter, named in the subtitle
# Semantic exception (default-style-guide.md): Erythrocytes take the matte-red anchor for the
# blood association; every other group takes the next free Imprint position in order.
SEMANTIC = {"Erythrocytes": "#AE3030"}

# Columns: set these to your table's column names
DIM_1 = "t-SNE Dimension 1"  # role: x
DIM_2 = "t-SNE Dimension 2"  # role: y
CELL_TYPE = "Cell Type"  # role: label

# Data: replace this block with your own table, for example df = pd.read_csv("embedding.csv")
# Simulated single-cell RNA-seq: 1,500 transcriptomes over 50 marker genes, reduced to 2D with t-SNE
np.random.seed(42)
cell_types = ["T Cells", "B Cells", "NK Cells", "Monocytes", "Dendritic Cells", "Erythrocytes"]
gene_expression, cluster_ids = make_blobs(
    n_samples=1500, n_features=50, centers=len(cell_types), cluster_std=6.0, center_box=(-30, 30), random_state=42
)
embedding_2d = TSNE(n_components=2, perplexity=PERPLEXITY, random_state=42, max_iter=1000).fit_transform(
    gene_expression
)
df = pd.DataFrame(
    {DIM_1: embedding_2d[:, 0], DIM_2: embedding_2d[:, 1], CELL_TYPE: [cell_types[i] for i in cluster_ids]}
)

# Plot: reads only df and the constants above
groups = list(df[CELL_TYPE].unique())
free_colors = [c for c in IMPRINT_PALETTE if c not in SEMANTIC.values()]
colors = {}
for group in groups:
    colors[group] = SEMANTIC.get(group) or free_colors[len([g for g in colors if g not in SEMANTIC]) % len(free_colors)]

fig = go.Figure()
for group in groups:
    rows = df[df[CELL_TYPE] == group]
    fig.add_trace(
        go.Scatter(
            x=rows[DIM_1],
            y=rows[DIM_2],
            mode="markers",
            name=str(group),
            marker={"color": colors[group], "size": 9, "opacity": 0.65, "line": {"color": PAGE_BG, "width": 0.5}},
            hovertemplate=f"<b>%{{fullData.name}}</b><br>{DIM_1}: %{{x:.2f}}<br>{DIM_2}: %{{y:.2f}}<extra></extra>",
        )
    )

# Centroid labels: on each cluster's x centroid, offset below its point cloud so they never cover points
y_margin = 0.06 * (df[DIM_2].max() - df[DIM_2].min())
for group in groups:
    rows = df[df[CELL_TYPE] == group]
    fig.add_annotation(
        x=float(rows[DIM_1].mean()),
        y=float(rows[DIM_2].min()) - y_margin,
        yanchor="top",
        text=f"<b>{group}</b>",
        showarrow=False,
        font={"size": 12, "color": INK},
        bgcolor=ELEVATED_BG,
        bordercolor=INK_SOFT,
        borderwidth=2,
        borderpad=4,
        opacity=1.0,
    )

# Style
title_text = "Single-Cell RNA-Seq Clustering · scatter-embedding · python · plotly · anyplot.ai"
subtitle = f"t-SNE (perplexity={PERPLEXITY}) | {len(df):,} synthetic transcriptomes across {len(groups)} cell types"
fig.update_layout(
    autosize=False,
    width=800,
    height=450,
    title={
        "text": f"<b>{title_text}</b><br><sup>{subtitle}</sup>",
        "font": {"size": 15, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    xaxis={
        "title": {"text": DIM_1, "font": {"size": 12, "color": INK}},
        "showticklabels": False,
        "showgrid": True,
        "gridcolor": GRID,
        "showline": False,
        "zeroline": False,
    },
    yaxis={
        "title": {"text": DIM_2, "font": {"size": 12, "color": INK}},
        "showticklabels": False,
        "showgrid": True,
        "gridcolor": GRID,
        "showline": False,
        "zeroline": False,
    },
    legend={
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "font": {"size": 11, "color": INK_SOFT},
        "title": {"text": CELL_TYPE, "font": {"size": 12, "color": INK}},
    },
    hoverlabel={"bgcolor": ELEVATED_BG, "bordercolor": INK_SOFT, "font": {"color": INK, "size": 14}},
    margin={"l": 80, "r": 80, "t": 100, "b": 80},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
