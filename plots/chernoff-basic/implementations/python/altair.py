"""anyplot.ai
chernoff-basic: Chernoff Faces for Multivariate Data
Library: altair 6.1.0 | Python 3.13.13
Quality: pending | Updated: 2026-05-15
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
OBSERVATION = "Observation"  # role: observation_id
VARIABLES = ["Sepal length", "Sepal width", "Petal length", "Petal width"]  # role: variable_
SPECIES = "Species"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("flowers.csv")
# Each variable is already normalized to 0-1 (iris-like measurements of 12 flowers).
df = pd.DataFrame(
    {
        OBSERVATION: [f"Sample {i + 1}" for i in range(12)],
        VARIABLES[0]: [0.22, 0.83, 0.45, 0.12, 0.91, 0.67, 0.33, 0.78, 0.55, 0.95, 0.28, 0.61],
        VARIABLES[1]: [0.63, 0.45, 0.78, 0.89, 0.32, 0.56, 0.71, 0.41, 0.65, 0.25, 0.82, 0.48],
        VARIABLES[2]: [0.07, 0.69, 0.42, 0.05, 0.83, 0.55, 0.18, 0.76, 0.38, 0.95, 0.11, 0.62],
        VARIABLES[3]: [0.04, 0.54, 0.33, 0.02, 0.79, 0.48, 0.12, 0.67, 0.29, 0.88, 0.08, 0.52],
        SPECIES: ["setosa", "virginica", "versicolor", "setosa", "virginica", "versicolor"]
        + ["setosa", "virginica", "versicolor", "virginica", "setosa", "versicolor"],
    }
)

# Plot
SEPAL_LENGTH, SEPAL_WIDTH, PETAL_LENGTH, PETAL_WIDTH = VARIABLES  # feature order of the key below
VIEW_W, VIEW_H = 780, 396  # drawing area of the 800 x 450 chart after title and padding
KEY_W = 190  # left column for the key and the species legend
COLS = 4
cell_w = (VIEW_W - KEY_W) / COLS
cell_h = VIEW_H / int(np.ceil(len(df) / COLS))
groups = sorted(df[SPECIES].dropna().astype(str).unique())
group_color = alt.Color(
    "group:N", scale=alt.Scale(domain=groups, range=IMPRINT_PALETTE[: len(groups)]), legend=None, title=SPECIES
)

# Every feature is a polyline or closed polygon: kind -> rows of (shape id, point order, x, y, group)
parts = {kind: [] for kind in ["face", "eye", "pupil", "brow", "nose", "mouth"]}


def add(kind, shape_id, xs, ys, group):
    parts[kind] += [
        {"shape": f"{kind}-{shape_id}", "seq": k, "x": x, "y": y, "group": group}
        for k, (x, y) in enumerate(zip(xs, ys, strict=True))
    ]


def ellipse(cx, cy, rx, ry, n=48):
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return cx + rx * np.cos(t), cy + ry * np.sin(t)


for i, r in df.reset_index(drop=True).iterrows():
    cx = KEY_W + (i % COLS + 0.5) * cell_w
    cy = VIEW_H - (i // COLS + 0.5) * cell_h + 6
    rx = 24 + 26 * r[SEPAL_LENGTH]  # face width
    ry = 26 + 18 * r[SEPAL_WIDTH]  # face height
    eye_r = 2.5 + 3.5 * r[PETAL_LENGTH]  # eye size
    slant = (r[PETAL_LENGTH] - 0.5) * 0.16 * ry  # eyebrow slant
    half_mouth = rx * (0.2 + 0.45 * r[PETAL_WIDTH])  # mouth width
    g = r[SPECIES]

    add("face", i, *ellipse(cx, cy, rx, ry, 72), g)
    eye_y = cy + 0.2 * ry
    for side in (-1, 1):
        ex = cx + side * 0.4 * rx
        add("eye", f"{i}{side}", *ellipse(ex, eye_y, eye_r, eye_r, 24), g)
        add("pupil", f"{i}{side}", *ellipse(ex, eye_y, eye_r * 0.5, eye_r * 0.5, 16), g)
        brow_y = eye_y + eye_r + 3
        # inner ends dip for large petals (a frown), rise for small ones
        add("brow", f"{i}{side}", [ex - 0.17 * rx, ex + 0.17 * rx], [brow_y - side * slant, brow_y + side * slant], g)
    add("nose", i, [cx, cx - 0.07 * rx, cx + 0.07 * rx], [cy + 0.08 * ry, cy - 0.16 * ry, cy - 0.16 * ry], g)
    mx = np.linspace(-half_mouth, half_mouth, 15)
    add("mouth", i, cx + mx, cy - 0.45 * ry - 0.18 * ry * (1 - (mx / half_mouth) ** 2), g)

frames = {kind: pd.DataFrame(rows) for kind, rows in parts.items()}


def shape_layer(kind, **mark):
    return (
        alt.Chart(frames[kind])
        .mark_line(**mark)
        .encode(
            x=alt.X("x:Q", axis=None, scale=alt.Scale(domain=[0, VIEW_W], nice=False)),
            y=alt.Y("y:Q", axis=None, scale=alt.Scale(domain=[0, VIEW_H], nice=False)),
            order="seq:O",
            detail="shape:N",
        )
    )


face = shape_layer("face", interpolate="linear-closed", strokeWidth=2.5, fillOpacity=0.4).encode(
    fill=group_color, stroke=group_color
)
eyes = shape_layer("eye", interpolate="linear-closed", strokeWidth=1.5, fill=PAGE_BG, stroke=INK)
pupils = shape_layer("pupil", interpolate="linear-closed", strokeWidth=0, fill=INK)
brows = shape_layer("brow", strokeWidth=2.5, strokeCap="round", stroke=INK)
noses = shape_layer("nose", strokeWidth=1.5, strokeJoin="round", stroke=INK_SOFT)
mouths = shape_layer("mouth", strokeWidth=2.5, strokeCap="round", stroke=INK)

# Observation labels under each face
label_df = pd.DataFrame(
    {
        "x": [KEY_W + (i % COLS + 0.5) * cell_w for i in range(len(df))],
        "y": [VIEW_H - (i // COLS + 1) * cell_h + 8 for i in range(len(df))],
        "label": df[OBSERVATION],
    }
)
labels = (
    alt.Chart(label_df)
    .mark_text(fontSize=10, fontWeight="bold", color=INK_SOFT)
    .encode(x=alt.X("x:Q", axis=None), y=alt.Y("y:Q", axis=None), text="label:N")
)

# Key: which variable drives which facial feature, then the species legend
key_rows = [
    ("Face width", SEPAL_LENGTH),
    ("Face height", SEPAL_WIDTH),
    ("Eye size", PETAL_LENGTH),
    ("Eyebrow slant", PETAL_LENGTH),
    ("Mouth width", PETAL_WIDTH),
]
key_df = pd.DataFrame(
    {
        "x": 8,
        "y": [VIEW_H - 22 - 20 * k for k in range(len(key_rows))],
        "text": [f"{feature} ← {variable}" for feature, variable in key_rows],
    }
)
species_head_y = VIEW_H - 4 - 20 * (len(key_rows) + 2)
key_head = pd.DataFrame(
    {"x": [8, 8], "y": [VIEW_H - 4, species_head_y], "text": ["Key (variables scaled 0-1)", SPECIES]}
)
legend_df = pd.DataFrame({"x": 14, "y": [species_head_y - 20 * (k + 1) for k in range(len(groups))], "group": groups})

text_pos = {"x": alt.X("x:Q", axis=None), "y": alt.Y("y:Q", axis=None)}
key_text = alt.Chart(key_df).mark_text(align="left", fontSize=11, color=INK_SOFT).encode(text="text:N", **text_pos)
key_title = (
    alt.Chart(key_head)
    .mark_text(align="left", fontSize=12, fontWeight="bold", color=INK)
    .encode(text="text:N", **text_pos)
)
legend_marks = alt.Chart(legend_df).mark_circle(size=110, opacity=1, stroke=None).encode(color=group_color, **text_pos)
legend_text = (
    alt.Chart(legend_df).mark_text(align="left", fontSize=11, dx=12, color=INK_SOFT).encode(text="group:N", **text_pos)
)

chart = (
    alt.layer(face, eyes, pupils, brows, noses, mouths, labels, key_text, key_title, legend_marks, legend_text)
    .properties(
        width=800,
        height=450,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title(
            "chernoff-basic · python · altair · anyplot.ai",
            fontSize=16,
            color=INK,
            subtitle="One face per flower: each measurement drives one facial feature, color marks the species",
            subtitleFontSize=11,
            subtitleColor=INK_SOFT,
        ),
    )
    .configure_view(stroke=None)
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
chart.save(f"plot-{THEME}.html")
