""" anyplot.ai
heatmap-clustered: Clustered Heatmap
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 85/100 | Updated: 2026-12-19
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    coord_cartesian,
    element_blank,
    element_rect,
    element_text,
    geom_segment,
    geom_text,
    geom_tile,
    ggplot,
    guide_colorbar,
    guides,
    labs,
    scale_fill_gradient2,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)
from scipy.cluster.hierarchy import dendrogram, linkage


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: diverging ends and the theme-adaptive midpoint
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
DIV_LOW, DIV_HIGH = IMPRINT_PALETTE[4], IMPRINT_PALETTE[2]
DIV_MID = "#FAF8F1" if THEME == "light" else "#1A1A17"

# Constants
CLUSTER_METHOD = "ward"  # Ward linkage on Euclidean distance, the spec's common default
DEND_ROW_SHARE = 0.28  # row dendrogram width, as a share of the matrix width
DEND_COL_SHARE = 0.22  # column dendrogram height, as a share of the matrix height
GAP = 0.4  # space between a dendrogram and the matrix, in cell units
LABEL_MARGIN = 6.2  # room below the matrix for the rotated column labels, in cell units

# Columns: set these to your table's column names
CUSTOMER = "Customer"  # role: y
METRIC = "Behavior metric"  # role: x
VALUE = "Z-score vs. all customers"  # role: value

# Data: replace this block with your own long table, one row per cell, for example df = pd.read_csv("behavior.csv")
# Customer segmentation: 24 customers x 12 standardized behavior metrics, three hidden segments
rng = np.random.default_rng(42)
metrics = [
    "Order frequency",
    "Basket size",
    "Loyalty points",
    "Premium share",
    "Discount usage",
    "Cart abandonment",
    "Coupon redemption",
    "Return rate",
    "Email opens",
    "App sessions",
    "Weekend share",
    "Support tickets",
]
segment_profiles = np.array(
    [
        [1.6, 1.4, 1.5, 1.3, -1.2, -0.9, -1.0, -0.6, 0.4, 0.8, 0.0, -0.5],  # loyal big spenders
        [0.0, -1.1, -0.5, -1.4, 1.7, 1.2, 1.6, 0.9, 0.3, -0.2, 0.5, 0.2],  # bargain hunters
        [-1.5, -0.6, -1.2, -0.3, -0.4, 0.6, -0.5, 0.0, -1.2, 1.4, 1.2, 1.1],  # casual browsers
    ]
)
segment_of = rng.permutation(np.repeat([0, 1, 2], [9, 8, 7]))
values = segment_profiles[segment_of] + rng.normal(0, 0.45, size=(len(segment_of), len(metrics)))
customers = [f"C{i + 1:02d}" for i in range(len(segment_of))]
df = pd.DataFrame(
    {
        CUSTOMER: np.repeat(customers, len(metrics)),
        METRIC: np.tile(metrics, len(customers)),
        VALUE: values.round(2).ravel(),
    }
)

# Plot: reads only df and the constants above
matrix = df.pivot_table(index=CUSTOMER, columns=METRIC, values=VALUE, sort=False, dropna=False)
# The clustering orders rows and columns; a missing cell is imputed with its column mean for the ordering only
filled = matrix.fillna(matrix.mean()).fillna(0.0).to_numpy()
links = {"row": linkage(filled, method=CLUSTER_METHOD), "col": linkage(filled.T, method=CLUSTER_METHOD)}
dends = {side: dendrogram(link, no_plot=True) for side, link in links.items()}
table = matrix.iloc[dends["row"]["leaves"], dends["col"]["leaves"]]
n_rows, n_cols = table.shape

# One unit per cell; the heatmap spans x 0..n_cols and y 0..n_rows, first leaf at the top
dend_w = DEND_ROW_SHARE * n_cols
dend_h = DEND_COL_SHARE * n_rows

# A missing cell stays uncolored: it has no tile
tiles = pd.DataFrame(
    {
        "x": np.tile(np.arange(n_cols) + 0.5, n_rows),
        "y": np.repeat(n_rows - np.arange(n_rows) - 0.5, n_cols),
        "value": table.to_numpy().ravel(),
    }
).dropna()

# Turn scipy's dendrogram coordinates into segments in heatmap units
segments = {}
for side, n_leaves, leaves_on_y in (("row", n_rows, True), ("col", n_cols, False)):
    top = links[side][:, 2].max()
    rows = []
    for leaf_pos, height in zip(dends[side]["icoord"], dends[side]["dcoord"], strict=True):
        pos = [(p - 5) / 10 + 0.5 for p in leaf_pos]
        dist = [h / top for h in height]
        for k in range(len(pos) - 1):
            if leaves_on_y:  # leaves on y (top-down), distance grows leftwards
                rows.append(
                    (-GAP - dist[k] * dend_w, -GAP - dist[k + 1] * dend_w, n_leaves - pos[k], n_leaves - pos[k + 1])
                )
            else:  # leaves on x, distance grows upwards
                rows.append((pos[k], pos[k + 1], n_rows + GAP + dist[k] * dend_h, n_rows + GAP + dist[k + 1] * dend_h))
    segments[side] = pd.DataFrame(rows, columns=["x", "xend", "y", "yend"])

row_labels = pd.DataFrame({"x": n_cols + 0.3, "y": n_rows - np.arange(n_rows) - 0.5, "label": table.index.tolist()})
col_labels = pd.DataFrame({"x": np.arange(n_cols) + 0.5, "y": -0.3, "label": table.columns.tolist()})

title = "heatmap-clustered · python · plotnine · anyplot.ai"
limit = np.nanmax(np.abs(table.to_numpy()))

plot = (
    ggplot()
    + geom_tile(aes(x="x", y="y", fill="value"), data=tiles, width=0.96, height=0.96)
    + geom_segment(aes(x="x", xend="xend", y="y", yend="yend"), data=segments["row"], color=INK_SOFT, size=0.5)
    + geom_segment(aes(x="x", xend="xend", y="y", yend="yend"), data=segments["col"], color=INK_SOFT, size=0.5)
    + geom_text(aes(x="x", y="y", label="label"), data=row_labels, ha="left", size=6.5, color=INK_SOFT)
    + geom_text(
        aes(x="x", y="y", label="label"), data=col_labels, ha="right", va="top", size=6.5, color=INK_SOFT, angle=45
    )
    + scale_fill_gradient2(low=DIV_LOW, mid=DIV_MID, high=DIV_HIGH, midpoint=0, limits=(-limit, limit), name=VALUE)
    + guides(fill=guide_colorbar(nbin=64, theme=theme(legend_title_position="top")))
    + scale_x_continuous(breaks=[], expand=(0, 0))
    + scale_y_continuous(breaks=[], expand=(0, 0))
    + coord_cartesian(
        xlim=(-GAP - dend_w - 0.3, n_cols + 2.6), ylim=(-LABEL_MARGIN, n_rows + GAP + dend_h + 0.3), expand=False
    )
    + labs(x="", y="", title=title)
    + theme_minimal()
    + theme(
        figure_size=(6, 6),
        text=element_text(size=8),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_grid_major=element_blank(),
        panel_grid_minor=element_blank(),
        plot_title=element_text(size=13, ha="center", color=INK),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        legend_position="bottom",
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_title=element_text(size=9, color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_key_width=200,
        legend_key_height=10,
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in", verbose=False)
