"""anyplot.ai
biplot-pca: PCA Biplot with Scores and Loading Vectors
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image
from sklearn.datasets import load_iris
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
LOADING_SCALE = 4.2  # one common factor that brings the arrows to the scale of the scores
LABEL_PUSH = 1.15  # variable names sit slightly beyond the arrow tips
CANVAS = 600  # whole square chart
WIDTH = 588  # slightly narrower: the y-axis title and ticks need less room than the title and x axis,
# so the fitted plotting area comes out square (both axes get the same length per unit); the rest is page margin
VIEW = CANVAS - 80  # approximate plotting area, used to judge how close two arrow tips are
TARGET = (2400, 2400)

# Columns: set these to your table's column names
FEATURES = ["Sepal Length", "Sepal Width", "Petal Length", "Petal Width"]  # role: feature_
SPECIES = "Species"  # role: labels

# Data: replace this block with your own table, for example df = pd.read_csv("measurements.csv")
iris = load_iris()
df = pd.DataFrame(iris.data, columns=FEATURES)
df[SPECIES] = iris.target_names[iris.target]

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
PC1, PC2 = "PC1", "PC2"
VARIABLE = "Variable"

# PCA on standardized features
pca = PCA(n_components=2, random_state=42)
df = df.dropna(subset=FEATURES)  # PCA needs complete rows
scores = pca.fit_transform(StandardScaler().fit_transform(df[FEATURES]))
var_explained = pca.explained_variance_ratio_ * 100

scores_df = pd.DataFrame({PC1: scores[:, 0], PC2: scores[:, 1], SPECIES: df[SPECIES]})
loadings_df = pd.DataFrame(
    {VARIABLE: FEATURES, PC1: pca.components_[0] * LOADING_SCALE, PC2: pca.components_[1] * LOADING_SCALE}
)

# One symmetric limit for both axes (same length per unit), derived from everything that is drawn
lim = float(
    np.ceil(
        max(scores_df[[PC1, PC2]].abs().to_numpy().max(), loadings_df[[PC1, PC2]].abs().to_numpy().max() * LABEL_PUSH)
        + 0.3
    )
)

# Arrow shafts: origin -> loading tip, one line per variable
arrow_df = pd.concat(
    [
        pd.DataFrame({"x": 0.0, "y": 0.0, VARIABLE: FEATURES, "order": 0}),
        pd.DataFrame({"x": loadings_df[PC1], "y": loadings_df[PC2], VARIABLE: FEATURES, "order": 1}),
    ],
    ignore_index=True,
)

# Arrowhead rotation (clockwise from "up"); units are equal on both axes, so data space is pixel space
loadings_df["angle"] = np.degrees(np.arctan2(loadings_df[PC1], loadings_df[PC2]))
loadings_df["label_x"] = loadings_df[PC1]
loadings_df["label_y"] = loadings_df[PC2]

x_axis = alt.X(
    f"{PC1}:Q",
    title=f"{PC1} ({var_explained[0]:.1f}% of variance)",
    scale=alt.Scale(domain=[-lim, lim], nice=False),
    axis=alt.Axis(values=list(range(-int(lim), int(lim) + 1))),
)
y_axis = alt.Y(
    f"{PC2}:Q",
    title=f"{PC2} ({var_explained[1]:.1f}% of variance)",
    scale=alt.Scale(domain=[-lim, lim], nice=False),
    axis=alt.Axis(values=list(range(-int(lim), int(lim) + 1))),
)

scatter = (
    alt.Chart(scores_df)
    .mark_point(size=28, opacity=0.8, filled=True)
    .encode(
        x=x_axis,
        y=y_axis,
        color=alt.Color(
            SPECIES.translate(ESCAPE),
            type="nominal",
            title=SPECIES,
            scale=alt.Scale(range=IMPRINT_PALETTE),
            legend=alt.Legend(symbolSize=90, orient="top-right", offset=8, padding=8, labelLimit=200),
        ),
        tooltip=[
            alt.Tooltip(SPECIES.translate(ESCAPE), title=SPECIES),
            alt.Tooltip(f"{PC1}:Q", format=".2f"),
            alt.Tooltip(f"{PC2}:Q", format=".2f"),
        ],
    )
)

arrows = (
    alt.Chart(arrow_df)
    .mark_line(color=INK_SOFT, strokeWidth=1.4, opacity=0.9)
    .encode(x="x:Q", y="y:Q", detail=f"{VARIABLE}:N", order="order:O")
)

arrowheads = (
    alt.Chart(loadings_df)
    .mark_point(shape="triangle", size=60, color=INK_SOFT, opacity=0.9, filled=True)
    .encode(x=f"{PC1}:Q", y=f"{PC2}:Q", angle=alt.Angle("angle:Q", scale=None))
)

# Tips that sit close together: the higher name stands just above its tip, the lower one right of it and lower
tip_px = np.column_stack([loadings_df[PC1], loadings_df[PC2]]) * (VIEW / (2 * lim))
gaps = np.linalg.norm(tip_px[:, None] - tip_px[None], axis=2) + np.eye(len(tip_px)) * 1e9
nearest = gaps.argmin(axis=1)
close = gaps.min(axis=1) < 40
higher = loadings_df[PC2].to_numpy() >= loadings_df[PC2].to_numpy()[nearest]
loadings_df["place"] = np.where(
    close, np.where(higher, "above", "below"), np.where(loadings_df[PC1] >= 0, "right", "left")
)

label_base = alt.Chart(loadings_df).encode(x="label_x:Q", y="label_y:Q", text=f"{VARIABLE}:N")
label_parts = []
for align, dx, dy, place in (
    ("left", 6, 0, "right"),
    ("right", -6, 0, "left"),
    ("left", 2, -18, "above"),
    ("left", 6, 8, "below"),
):
    cond = f"datum.place == '{place}'"
    # a page-colored halo under the ink text keeps names readable over score points
    halo = label_base.mark_text(
        fontSize=10,
        fontWeight="bold",
        color=PAGE_BG,
        stroke=PAGE_BG,
        strokeWidth=1.5,
        strokeOpacity=0.6,
        align=align,
        dx=dx,
        dy=dy,
    )
    text = label_base.mark_text(fontSize=10, fontWeight="bold", color=INK, align=align, dx=dx, dy=dy)
    label_parts += [halo.transform_filter(cond), text.transform_filter(cond)]
loading_labels = alt.layer(*label_parts)

origin = (
    alt.Chart(pd.DataFrame({"x": [0.0], "y": [0.0]}))
    .mark_point(size=40, color=INK_SOFT, shape="cross", strokeWidth=1.2)
    .encode(x="x:Q", y="y:Q")
)

chart = (
    alt.layer(scatter, arrows, arrowheads, loading_labels, origin)
    .properties(
        width=WIDTH,
        height=CANVAS,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title("biplot-pca · python · altair · anyplot.ai", fontSize=16, anchor="middle", color=INK),
    )
    .configure_view(fill=PAGE_BG, stroke=INK_SOFT)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.10,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=12,
    )
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        titleFontSize=12,
        labelFontSize=10,
    )
    .interactive()
)

# Output: pad (never crop) the rendered PNG up to the exact target canvas
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")
img = Image.open(f"plot-{THEME}.png").convert("RGB")
if img.width > TARGET[0] or img.height > TARGET[1]:
    # long column names or many rows add padding: scale the whole render down instead of cropping it
    fit = min(TARGET[0] / img.width, TARGET[1] / img.height)
    img = img.resize((int(img.width * fit), int(img.height * fit)), Image.LANCZOS)
canvas = Image.new("RGB", TARGET, PAGE_BG)
canvas.paste(img, ((TARGET[0] - img.width) // 2, (TARGET[1] - img.height) // 2))
canvas.save(f"plot-{THEME}.png")
