"""anyplot.ai
radar-multi: Multi-Series Radar Chart
Library: altair 6.2.2 | Python 3.13.15
Quality: pending | Updated: 2026-08-17
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per series in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
GRID_LEVELS = [20, 40, 60, 80, 100]  # value rings of the 0-100 scale

# Columns: set these to your table's column names
ATTRIBUTE = "Attribute"  # role: category
PRODUCT = "Product"  # role: series
SCORE = "Score"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("scores.csv")
attributes = ["Price", "Quality", "Durability", "Support", "Features", "Design"]
scores = {
    "Product A": [85, 70, 90, 65, 80, 75],
    "Product B": [60, 85, 75, 90, 70, 80],
    "Product C": [75, 65, 80, 70, 95, 85],
}
df = pd.DataFrame(
    {
        ATTRIBUTE: attributes * len(scores),
        PRODUCT: [name for name in scores for _ in attributes],
        SCORE: [value for values in scores.values() for value in values],
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
PRODUCT_FIELD = PRODUCT.translate(ESCAPE)
ATTRIBUTE_FIELD = ATTRIBUTE.translate(ESCAPE)
SCORE_FIELD = SCORE.translate(ESCAPE)

categories = list(df[ATTRIBUTE].unique())
series_list = list(df[PRODUCT].unique())
n_categories = len(categories)
top = max(GRID_LEVELS)

# One spoke per attribute, evenly spaced, the first one pointing up
angles = {cat: np.pi / 2 - i * 2 * np.pi / n_categories for i, cat in enumerate(categories)}
df["angle"] = df[ATTRIBUTE].map(angles)
df["x"] = df[SCORE] * np.cos(df["angle"])
df["y"] = df[SCORE] * np.sin(df["angle"])
df["order"] = df[ATTRIBUTE].map({cat: i for i, cat in enumerate(categories)})


def polar(radius, angle, rank):
    angle = np.atleast_1d(angle)
    return pd.DataFrame({"x": radius * np.cos(angle), "y": radius * np.sin(angle), "order": rank})


angle_list = list(angles.values())
rank_list = list(range(n_categories))

# Hexagonal grid rings, spokes, axis labels and ring value labels
grid_df = pd.concat([polar(r, np.array(angle_list), rank_list).assign(radius=r) for r in GRID_LEVELS])
spoke_df = pd.concat(
    [polar(r, a, rank).assign(spoke_id=i) for i, a in enumerate(angle_list) for rank, r in enumerate([0, top * 1.05])]
)
label_df = polar(top * 1.25, np.array(angle_list), rank_list).assign(category=categories)
value_label_df = pd.concat(
    [polar(r, np.array(angle_list), rank_list).assign(value=str(r)) for r in GRID_LEVELS], ignore_index=True
)
value_label_df["x"] += 8
value_label_df["y"] += 2

# Domain sized to the hexagon's label geometry plus a text buffer
half = top * 1.25 + 18
axis_domain = [-half, half]
x_enc = alt.X("x:Q", scale=alt.Scale(domain=axis_domain), axis=None)
y_enc = alt.Y("y:Q", scale=alt.Scale(domain=axis_domain), axis=None)
color_scale = alt.Scale(domain=series_list, range=IMPRINT_PALETTE)

# Legend-bound selection: click a series to isolate it in the saved HTML
legend_selection = alt.selection_point(fields=[PRODUCT_FIELD], bind="legend")
fill_opacity = alt.condition(legend_selection, alt.value(0.25), alt.value(0.05))
stroke_opacity = alt.condition(legend_selection, alt.value(0.9), alt.value(0.15))

grid_lines = (
    alt.Chart(grid_df)
    .mark_line(strokeWidth=1.5, opacity=0.15, interpolate="linear-closed")
    .encode(x=x_enc, y=y_enc, detail="radius:N", order="order:Q", stroke=alt.value(INK_SOFT))
)
spokes = (
    alt.Chart(spoke_df)
    .mark_line(strokeWidth=1.5, opacity=0.25)
    .encode(x=x_enc, y=y_enc, detail="spoke_id:N", order="order:Q", stroke=alt.value(INK_SOFT))
)

# Filled polygons: a line mark with linear-closed interpolation closes the path
# and fills it (mark_area would fill toward a baseline and spike).
fills = [
    alt.Chart(df[df[PRODUCT] == name])
    .mark_line(interpolate="linear-closed", fill=IMPRINT_PALETTE[i], fillOpacity=0.25, strokeWidth=0)
    .encode(x=x_enc, y=y_enc, opacity=fill_opacity, order="order:Q")
    for i, name in enumerate(series_list)
]
outlines = (
    alt.Chart(df)
    .mark_line(strokeWidth=3.5, interpolate="linear-closed")
    .encode(
        x=x_enc,
        y=y_enc,
        color=alt.Color(
            PRODUCT_FIELD,
            type="nominal",
            title=PRODUCT,
            scale=color_scale,
            legend=alt.Legend(
                titleFontSize=10,
                labelFontSize=10,
                orient="none",
                legendX=0,
                legendY=0,
                symbolSize=120,
                symbolStrokeWidth=2,
                fillColor=ELEVATED_BG,
                strokeColor=INK_SOFT,
                labelColor=INK_SOFT,
                titleColor=INK,
            ),
        ),
        opacity=stroke_opacity,
        order="order:Q",
    )
)
points = (
    alt.Chart(df)
    .mark_circle(size=160)
    .encode(
        x=x_enc,
        y=y_enc,
        color=alt.Color(PRODUCT_FIELD, type="nominal", scale=color_scale, legend=None),
        opacity=stroke_opacity,
        tooltip=[
            alt.Tooltip(PRODUCT_FIELD, type="nominal", title=PRODUCT),
            alt.Tooltip(ATTRIBUTE_FIELD, type="nominal", title=ATTRIBUTE),
            alt.Tooltip(SCORE_FIELD, type="quantitative", title=SCORE),
        ],
    )
)
labels = (
    alt.Chart(label_df)
    .mark_text(fontSize=13, fontWeight="bold")
    .encode(x=x_enc, y=y_enc, text="category:N", color=alt.value(INK))
)
value_labels = (
    alt.Chart(value_label_df)
    .mark_text(fontSize=10, align="left", baseline="middle")
    .encode(x=x_enc, y=y_enc, text="value:N", color=alt.value(INK_SOFT))
)

chart = (
    alt.layer(grid_lines, spokes, *fills, outlines, points, labels, value_labels)
    .add_params(legend_selection)
    .properties(
        width=600,
        height=600,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            "radar-multi · python · altair · anyplot.ai", fontSize=16, anchor="middle", offset=20, color=INK
        ),
    )
    .configure_view(strokeWidth=0, fill=PAGE_BG)
    .configure_legend(strokeColor=INK_SOFT, padding=15, labelColor=INK_SOFT, titleColor=INK)
)

# Save: PNG padded (never cropped) to the exact square canvas, then the HTML
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
TW, TH = 2400, 2400
img = Image.open(f"plot-{THEME}.png").convert("RGB")
if img.size != (TW, TH):
    scale = min(1.0, TW / img.width, TH / img.height)
    img = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
    canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    canvas.paste(img, ((TW - img.width) // 2, (TH - img.height) // 2))
    canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")
