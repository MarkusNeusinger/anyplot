"""anyplot.ai
dendrogram-basic: Basic Dendrogram
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os
import sys


# Remove the script directory from sys.path to avoid shadowing the altair package
# (this file is named altair.py — same as the library being imported)
sys.path = [p for p in sys.path if p != sys.path[0]] if len(sys.path) > 1 else sys.path

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image
from scipy.cluster.hierarchy import dendrogram, linkage
from sklearn.datasets import load_iris


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
LINKAGE_METHOD = "ward"  # merge rule of the hierarchical clustering
COLOR_CUT = 0.5  # branches below this share of the top merge distance take a cluster color

# Columns: set these to your table's column names
FLOWER = "Flower"  # role: labels
FEATURES = ["Sepal length (cm)", "Sepal width (cm)", "Petal length (cm)", "Petal width (cm)"]  # role: feature_

# Data: replace this block with your own table (one row per item), for example df = pd.read_csv("samples.csv")
iris = load_iris()
rows = list(range(0, 150, 10))
species = [iris.target_names[iris.target[i]].capitalize() for i in rows]
df = pd.DataFrame(iris.data[rows], columns=FEATURES)
df.insert(0, FLOWER, [f"{name}-{i}" for name, i in zip(species, rows, strict=True)])

# Plot: reads only df and the constants above
# Items with a missing measurement are left out; features are standardized so no unit dominates
table = df.dropna(subset=FEATURES).reset_index(drop=True)
features = table[FEATURES].to_numpy(dtype=float)
spread = features.std(axis=0)
features = (features - features.mean(axis=0)) / np.where(spread > 0, spread, 1.0)
Z = linkage(features, method=LINKAGE_METHOD)
tree = dendrogram(Z, no_plot=True, color_threshold=COLOR_CUT * Z[:, 2].max())

# Branch colors: scipy names each link's cluster 'C1', 'C2', ...; links above the cut are 'C0'
cluster_color = {"C0": MUTED}
for name in sorted(set(tree["color_list"]) - {"C0"}):
    cluster_color[name] = IMPRINT_PALETTE[(int(name[1:]) - 1) % len(IMPRINT_PALETTE)]

# Each link is three segments: left leg, crossbar, right leg
segments = []
for xs, ys, name in zip(tree["icoord"], tree["dcoord"], tree["color_list"], strict=True):
    for k in range(3):
        segments.append(
            {
                "x": xs[k],
                "x2": xs[k + 1],
                "y": ys[k],
                "y2": ys[k + 1],
                "cluster": cluster_color[name],
                "merge": round(max(ys), 2),
            }
        )
segments = pd.DataFrame(segments)

# Leaves sit at 5, 15, 25, ... in tree order; the x axis writes the sample name at each
leaf_x = [5 + 10 * i for i in range(len(tree["leaves"]))]
leaf_names = table[FLOWER].iloc[tree["leaves"]].tolist()
label_lookup = "{" + ",".join(f"'{x}':'{name}'" for x, name in zip(leaf_x, leaf_names, strict=True)) + "}"

x_scale = alt.Scale(domain=[min(leaf_x) - 6, max(leaf_x) + 6], nice=False)
y_scale = alt.Scale(domain=[0, Z[:, 2].max() * 1.05], nice=False)

chart = (
    alt.Chart(segments)
    .mark_rule(strokeWidth=3, strokeCap="round")
    .encode(
        x=alt.X(
            "x",
            type="quantitative",
            scale=x_scale,
            title=None,
            axis=alt.Axis(
                values=leaf_x,
                labelExpr=f"{label_lookup}[datum.value]",
                labelAngle=-45,
                labelAlign="right",
                labelBaseline="middle",
                labelPadding=8,
                labelFontSize=11,
                labelLimit=140,
                labelOverlap=False,
                ticks=False,
                grid=False,
            ),
        ),
        x2="x2",
        y=alt.Y(
            "y",
            type="quantitative",
            scale=y_scale,
            title=f"Distance ({LINKAGE_METHOD.capitalize()} linkage)",
            axis=alt.Axis(tickCount=7),
        ),
        y2="y2",
        color=alt.Color("cluster", type="nominal", scale=None, legend=None),
        tooltip=[alt.Tooltip("merge", type="quantitative", title="Merge distance", format=".2f")],
    )
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title("dendrogram-basic · python · altair · anyplot.ai", fontSize=16, color=INK),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.12,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=11,
        titleFontSize=13,
    )
)

# Save
TW, TH = 3200, 1800
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
chart.save(f"plot-{THEME}.html")
