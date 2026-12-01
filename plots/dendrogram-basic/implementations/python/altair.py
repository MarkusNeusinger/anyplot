"""anyplot.ai
dendrogram-basic: Basic Dendrogram
Library: altair 6.2.1 | Python 3.13.13
Quality: pending | Updated: 2026-06-18
"""

import os
import sys


# Remove the script directory from sys.path to avoid shadowing the altair package
# (this file is named altair.py — same as the library being imported)
sys.path = [p for p in sys.path if p != sys.path[0]] if len(sys.path) > 1 else sys.path

import altair as alt
import pandas as pd
from scipy.cluster.hierarchy import dendrogram, fcluster, linkage
from sklearn.datasets import load_iris


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
N_CLUSTERS = 3  # branches below the cut that yields this many clusters take a cluster color
DISTANCE = "Distance (Ward's method)"  # axis title of the merge distance

# Data: replace this block with your own table, one row per item, labels as the index,
# one numeric column per measurement, for example df = pd.read_csv("items.csv", index_col=0)
iris = load_iris(as_frame=True)
rows = list(range(0, 150, 10))
species = iris.target_names[iris.target.iloc[rows]]
df = iris.data.iloc[rows].copy()
df.index = [f"{name.capitalize()}-{i}" for name, i in zip(species, rows, strict=True)]

# Plot
Z = linkage(df.to_numpy(), method="ward")
dendro = dendrogram(Z, labels=list(df.index), no_plot=True)
n_leaves = len(df)

# Cluster per leaf, numbered in leaf order so the left-most cluster takes the first color
cut = fcluster(Z, t=N_CLUSTERS, criterion="maxclust")
cluster_order = list(dict.fromkeys(cut[i] for i in dendro["leaves"]))
BETWEEN = "Between clusters"
cluster_names = [f"Cluster {k + 1}" for k in range(len(cluster_order))]
leaf_cluster = {
    5 + 10 * pos: cluster_names[cluster_order.index(cut[leaf])] for pos, leaf in enumerate(dendro["leaves"])
}

# One link per merge: two legs at their child's cluster color, the crossbar at the merge's.
# A leg ending at height 0 meets a leaf; any other leg meets the crossbar of an earlier link.
joint_cluster = {}
segments = []
for xs, ys in zip(dendro["icoord"], dendro["dcoord"], strict=True):
    legs = [leaf_cluster[xs[k]] if ys[k] == 0 else joint_cluster[(xs[k], ys[k])] for k in (0, 3)]
    crossbar = legs[0] if legs[0] == legs[1] else BETWEEN
    joint_cluster[((xs[1] + xs[2]) / 2, ys[1])] = crossbar
    for k, group in enumerate((legs[0], crossbar, legs[1])):
        segments.append(
            {"x": xs[k], "y": ys[k], "x2": xs[k + 1], "y2": ys[k + 1], "cluster": group, "distance": round(max(ys), 2)}
        )
segments_df = pd.DataFrame(segments)

# Leaves sit on a common baseline, ten units apart, in the tree's order
leaf_x = [5 + 10 * i for i in range(n_leaves)]
leaf_expr = "{" + ",".join(f"'{x}':'{name}'" for x, name in zip(leaf_x, dendro["ivl"], strict=True)) + "}"
y_top = segments_df["y"].max() * 1.05
x_domain = [min(leaf_x) - 10, max(leaf_x) + 10]

legend_domain = cluster_names + [BETWEEN]
legend_range = IMPRINT_PALETTE[: len(cluster_names)] + [INK_MUTED]
cluster_selection = alt.selection_point(fields=["cluster"], bind="legend")

leaf_axis = alt.Axis(
    title=None,
    values=leaf_x,
    labelExpr=f"{leaf_expr}[toString(datum.value)]",
    labelAngle=-45,
    labelFontSize=11,
    labelColor=INK,
    labelPadding=6,
    ticks=True,
    labelOverlap=False,
    grid=False,
)

chart = (
    alt.Chart(segments_df)
    .mark_rule(strokeWidth=3, strokeCap="round")
    .encode(
        x=alt.X("x:Q", scale=alt.Scale(domain=x_domain, nice=False), axis=leaf_axis),
        x2="x2:Q",
        y=alt.Y("y:Q", title=DISTANCE, scale=alt.Scale(domain=[0, y_top], nice=False)),
        y2="y2:Q",
        color=alt.Color(
            "cluster:N",
            title="Branch color",
            sort=None,
            scale=alt.Scale(domain=legend_domain, range=legend_range),
            legend=alt.Legend(symbolType="stroke", symbolStrokeWidth=4, symbolSize=300, orient="right"),
        ),
        opacity=alt.condition(cluster_selection, alt.value(1.0), alt.value(0.2)),
        tooltip=[alt.Tooltip("distance:Q", title="Merge distance", format=".2f")],
    )
    .add_params(cluster_selection)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            "dendrogram-basic · python · altair · anyplot.ai",
            subtitle="Ward's linkage on 15 Iris flowers, branches colored by the three top-level clusters",
            fontSize=18,
            subtitleFontSize=13,
            subtitleColor=INK_SOFT,
            color=INK,
            anchor="start",
            offset=14,
        ),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_axis(
        labelFontSize=12,
        titleFontSize=14,
        titleColor=INK,
        labelColor=INK_SOFT,
        gridOpacity=0.15,
        gridDash=[3, 5],
        gridColor=INK,
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        tickSize=5,
    )
    .configure_legend(
        padding=12,
        cornerRadius=4,
        strokeColor=INK_SOFT,
        fillColor=ELEVATED_BG,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=12,
        titleFontSize=13,
    )
    .configure_title(subtitlePadding=6)
)

chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")
