"""anyplot.ai
scatter-embedding: t-SNE and UMAP Embedding Visualization
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os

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
LABEL_BG = "rgba(255,253,246,0.35)" if THEME == "light" else "rgba(36,36,32,0.35)"  # lets cluster points show through

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
PERPLEXITY = 30  # t-SNE key parameter, named in the subtitle

# Columns: set these to your table's column names
EMBEDDING_1 = "t-SNE Dimension 1"  # role: x
EMBEDDING_2 = "t-SNE Dimension 2"  # role: y
CELL_TYPE = "Cell Type"  # role: label

# Data: replace this block with your own table, for example df = pd.read_csv("embedding.csv")
# Simulated single-cell RNA-seq: 50 marker genes, six cell types, reduced to 2D with t-SNE
cell_types = ["T Cells", "B Cells", "NK Cells", "Monocytes", "Erythrocytes", "Dendritic Cells"]
gene_expression, groups = make_blobs(
    n_samples=1500, n_features=50, centers=len(cell_types), cluster_std=6.0, center_box=(-30, 30), random_state=42
)
embedding = TSNE(n_components=2, perplexity=PERPLEXITY, random_state=42, max_iter=1000).fit_transform(gene_expression)
df = pd.DataFrame(
    {EMBEDDING_1: embedding[:, 0], EMBEDDING_2: embedding[:, 1], CELL_TYPE: [cell_types[g] for g in groups]}
)

# Plot: one trace per cell type, labels at the cluster centroids
fig = go.Figure()
centroids = df.groupby(CELL_TYPE, sort=False)[[EMBEDDING_1, EMBEDDING_2]].mean()
for i, (cell_type, rows) in enumerate(df.groupby(CELL_TYPE, sort=False)):
    fig.add_trace(
        go.Scatter(
            x=rows[EMBEDDING_1],
            y=rows[EMBEDDING_2],
            mode="markers",
            name=str(cell_type),
            marker={"color": IMPRINT_PALETTE[i], "size": 9, "opacity": 0.65, "line": {"color": PAGE_BG, "width": 0.5}},
            hovertemplate="<b>%{fullData.name}</b><br>t-SNE 1: %{x:.2f}<br>t-SNE 2: %{y:.2f}<extra></extra>",
        )
    )
    fig.add_annotation(
        x=centroids.loc[cell_type, EMBEDDING_1],
        y=centroids.loc[cell_type, EMBEDDING_2],
        text=f"<b>{cell_type}</b>",
        showarrow=False,
        font={"size": 12, "color": INK},
        bgcolor=LABEL_BG,
        borderpad=2,
    )

# Layout
title_text = "Single-Cell RNA-Seq Clustering · scatter-embedding · python · plotly · anyplot.ai"
fig.update_layout(
    autosize=False,
    width=800,
    height=450,
    title={
        "text": (
            f"<b>{title_text}</b>"
            f"<br><sup>t-SNE (perplexity={PERPLEXITY}) | {len(df):,} synthetic transcriptomes "
            f"across {df[CELL_TYPE].nunique()} cell types</sup>"
        ),
        "font": {"size": 13, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    xaxis={
        "title": {"text": EMBEDDING_1, "font": {"size": 12, "color": INK}},
        "showticklabels": False,
        "showgrid": True,
        "gridcolor": GRID,
        "showline": False,
        "zeroline": False,
    },
    yaxis={
        "title": {"text": EMBEDDING_2, "font": {"size": 12, "color": INK}},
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
    margin={"l": 80, "r": 40, "t": 80, "b": 60},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
