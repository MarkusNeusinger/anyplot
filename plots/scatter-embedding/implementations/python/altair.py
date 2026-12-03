"""anyplot.ai
scatter-embedding: t-SNE and UMAP Embedding Visualization
Library: altair 6.2.2 | Python 3.13.14
Quality: pending | Updated: 2026-08-11
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image
from sklearn.datasets import make_blobs
from sklearn.manifold import TSNE


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
PERPLEXITY = 30  # the key t-SNE parameter named in the subtitle

# Columns: set these to your table's column names
TSNE_1 = "t-SNE Dimension 1"  # role: x
TSNE_2 = "t-SNE Dimension 2"  # role: y
CELL_TYPE = "Cell Type"  # role: label
ABBREVIATION = "Abbreviation"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("embedding.csv")
# Single-cell RNA-seq scenario: 7 cell types in 20 dimensions, varying compactness per type
np.random.seed(42)
cell_types = ["T cells", "B cells", "NK cells", "Monocytes", "Dendritic cells", "Macrophages", "Plasma cells"]
abbreviations = ["T", "B", "NK", "Mono", "DC", "Mac", "PC"]
cluster_stds = [1.2, 2.0, 1.5, 1.8, 1.0, 2.2, 1.6]
X_high, y_labels = make_blobs(
    n_samples=700, n_features=20, centers=len(cell_types), cluster_std=cluster_stds, random_state=42
)
X_2d = TSNE(n_components=2, perplexity=PERPLEXITY, random_state=42).fit_transform(X_high)
df = pd.DataFrame(
    {
        TSNE_1: X_2d[:, 0],
        TSNE_2: X_2d[:, 1],
        CELL_TYPE: [cell_types[i] for i in y_labels],
        ABBREVIATION: [abbreviations[i] for i in y_labels],
    }
)
df = df.iloc[np.argsort(y_labels, kind="stable")].reset_index(drop=True)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
groups = list(df[CELL_TYPE].unique())

centroids = df.groupby(CELL_TYPE, sort=False).agg({TSNE_1: "mean", TSNE_2: "mean", ABBREVIATION: "first"}).reset_index()

# Tighten the scale domain to the data extent (+6% pad): sparse t-SNE clusters
# otherwise leave large unused margins on the canvas.
x_pad = (df[TSNE_1].max() - df[TSNE_1].min()) * 0.06
y_pad = (df[TSNE_2].max() - df[TSNE_2].min()) * 0.06
x_scale = alt.Scale(domain=[df[TSNE_1].min() - x_pad, df[TSNE_1].max() + x_pad], nice=False)
y_scale = alt.Scale(domain=[df[TSNE_2].min() - y_pad, df[TSNE_2].max() + y_pad], nice=False)

# Interactive selection bound to the legend: clicking a cell type highlights its cluster
selection = alt.selection_point(fields=[CELL_TYPE], bind="legend")

scatter = (
    alt.Chart(df)
    .mark_circle(size=60, strokeWidth=0.5)
    .encode(
        x=alt.X(
            TSNE_1.translate(ESCAPE),
            type="quantitative",
            title=TSNE_1,
            scale=x_scale,
            axis=alt.Axis(labels=False, ticks=False, domain=False, grid=False),
        ),
        y=alt.Y(
            TSNE_2.translate(ESCAPE),
            type="quantitative",
            title=TSNE_2,
            scale=y_scale,
            axis=alt.Axis(labels=False, ticks=False, domain=False, grid=False),
        ),
        color=alt.Color(
            CELL_TYPE.translate(ESCAPE),
            type="nominal",
            title=CELL_TYPE,
            scale=alt.Scale(domain=groups, range=IMPRINT_PALETTE),
        ),
        opacity=alt.condition(selection, alt.value(0.55), alt.value(0.12)),
        stroke=alt.value(PAGE_BG),
        tooltip=[
            alt.Tooltip(CELL_TYPE.translate(ESCAPE), type="nominal", title=CELL_TYPE),
            alt.Tooltip(TSNE_1.translate(ESCAPE), type="quantitative", title=TSNE_1, format=".2f"),
            alt.Tooltip(TSNE_2.translate(ESCAPE), type="quantitative", title=TSNE_2, format=".2f"),
        ],
    )
    .add_params(selection)
)

# Abbreviated names at the centroids; a page-colored halo keeps them legible on every hue
centroid_marks = (
    alt.Chart(centroids)
    .mark_text(fontSize=13, fontWeight="bold", dy=-9, stroke=PAGE_BG, strokeWidth=0.75)
    .encode(
        x=alt.X(TSNE_1.translate(ESCAPE), type="quantitative", scale=x_scale),
        y=alt.Y(TSNE_2.translate(ESCAPE), type="quantitative", scale=y_scale),
        text=alt.Text(ABBREVIATION.translate(ESCAPE), type="nominal"),
        color=alt.value(INK),
    )
)

title_params = alt.TitleParams(
    text="scatter-embedding · python · altair · anyplot.ai",
    subtitle=f"t-SNE (perplexity={PERPLEXITY}) · synthetic scRNA-seq · {len(groups)} cell types, {len(df)} cells",
    fontSize=16,
    subtitleFontSize=12,
    color=INK,
    subtitleColor=INK_SOFT,
    anchor="start",
)

chart = (
    alt.layer(scatter, centroid_marks)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        title=title_params,
        background=PAGE_BG,
    )
    .interactive()
    .configure_view(fill=PAGE_BG, stroke="transparent")
    .configure_axis(titleColor=INK, titleFontSize=12)
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=10,
        cornerRadius=4,
        padding=8,
    )
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)

TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    # Never crop: scale an overshoot down as a whole, then centre on the canvas
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")
