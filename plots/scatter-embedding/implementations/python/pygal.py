"""anyplot.ai
scatter-embedding: t-SNE and UMAP Embedding Visualization
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os
import sys


# Work around naming conflict: pygal.py filename shadows pygal package
sys.path.pop(0)

import numpy as np
import pandas as pd
import pygal
from pygal.formatters import Significant
from pygal.style import Style
from sklearn.datasets import make_blobs
from sklearn.manifold import TSNE


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette, canonical order
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")
POINT_ALPHA = 0.65  # slight transparency for overlapping points

# Columns
X = "t-SNE Dimension 1"  # role: x
Y = "t-SNE Dimension 2"  # role: y
CELL_TYPE = "Cell type"  # role: label

# Data: replace this block with your own table, for example df = pd.read_csv("embedding.csv")
# 15-D single-cell RNA-seq-style blobs reduced to 2-D with t-SNE
cell_types = ["T-cells", "B-cells", "NK cells", "Monocytes", "Dendritic cells", "Neutrophils"]
np.random.seed(42)
X_high, cluster_id = make_blobs(n_samples=600, n_features=15, centers=len(cell_types), cluster_std=2.0, random_state=42)
embedding = TSNE(n_components=2, perplexity=30, max_iter=500, random_state=42).fit_transform(X_high)
order = np.argsort(cluster_id, kind="stable")
df = pd.DataFrame(
    {X: embedding[order, 0], Y: embedding[order, 1], CELL_TYPE: [cell_types[i] for i in cluster_id[order]]}
)

# Plot — pygal splits the title on "\n" into stacked lines, giving a native
# subtitle slot for the algorithm + key parameter (pygal has no dedicated
# subtitle field). value_formatter trims hover-tooltip coordinates to 3
# significant digits instead of pygal's noisy float default.
groups = df[CELL_TYPE].unique().tolist()
centroids = df.groupby(CELL_TYPE, sort=False)[[X, Y]].mean()


def with_alpha(hex_color, alpha):
    r, g, b = (int(hex_color[i : i + 2], 16) for i in (1, 3, 5))
    return f"rgba({r},{g},{b},{alpha})"


custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=tuple(with_alpha(c, POINT_ALPHA) for c in IMPRINT_PALETTE[: len(groups)]) + (INK,),
    title_font_size=66,
    label_font_size=56,
    major_label_font_size=56,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    legend_font_size=44,
    value_font_size=36,
)

# A thin ink-colored outline on every marker adds a CVD-safety margin for the
# 6-series borderline color range (style-guide "Optional outline pattern"),
# since pygal's XY chart has no per-series marker-shape API to fall back on.
dot_outline_css = f".dot {{ stroke: {INK} !important; stroke-width: 1.5px !important; stroke-opacity: 1 !important; }}"

chart = pygal.XY(
    style=custom_style,
    width=3200,
    height=1800,
    title="scatter-embedding · python · pygal · anyplot.ai\nt-SNE embedding · perplexity=30",
    x_title=X,
    y_title=Y,
    show_x_labels=False,
    show_y_labels=False,
    stroke=False,
    dots_size=6,
    print_values=False,
    value_formatter=Significant(3),
    truncate_legend=-1,
    legend_box_size=40,
    css=("file://style.css", "file://graph.css", f"inline:{dot_outline_css}"),
)

for name in groups:
    chart.add(name, list(zip(df.loc[df[CELL_TYPE] == name, X], df.loc[df[CELL_TYPE] == name, Y], strict=True)))

chart.add("Cluster centroids", list(zip(centroids[X], centroids[Y], strict=True)), dots_size=16)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
