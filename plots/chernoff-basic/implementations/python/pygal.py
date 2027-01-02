"""anyplot.ai
chernoff-basic: Chernoff Faces for Multivariate Data
Library: pygal 3.1.3 | Python 3.14.11
Quality: pending | Updated: 2027-01-02
"""

import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: one face color per car, in canonical order
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants: facial features in the order the variables drive them
FEATURES = ["Face width", "Face height", "Eye size", "Eye spacing", "Mouth curve", "Nose length", "Eyebrow slant"]

# Columns: set these to your table's column names
CAR = "Car"  # role: observation_id
METRICS = [
    "Engine power (hp)",
    "Fuel efficiency (mpg)",
    "Safety rating (stars)",
    "Comfort (1-10)",
    "Reliability (%)",
    "Price value (1-10)",
    "Handling (lateral g)",
]  # role: variable_

# Data: replace this block with your own table, for example df = pd.read_csv("cars.csv")
df = pd.DataFrame(
    {
        CAR: ["Aurora Sedan", "Ridgeback SUV", "Vortex GT", "Pebble City", "Regent Luxe"],
        METRICS[0]: [190, 260, 420, 130, 330],
        METRICS[1]: [34, 24, 21, 40, 26],
        METRICS[2]: [4.5, 4.0, 3.5, 4.0, 5.0],
        METRICS[3]: [7.0, 7.5, 5.0, 6.0, 9.5],
        METRICS[4]: [88, 80, 72, 92, 84],
        METRICS[5]: [7.5, 6.0, 4.5, 9.0, 5.0],
        METRICS[6]: [0.85, 0.78, 1.05, 0.82, 0.90],
    }
)

# Plot: reads only df and the constants above
WIDTH, HEIGHT = 3200, 1800
mapping = list(zip(FEATURES, METRICS, strict=False))  # a table with fewer variables leaves features neutral
values = df[[metric for _, metric in mapping]].apply(pd.to_numeric, errors="coerce")
span = values.max() - values.min()
normalized = np.full((len(df), len(FEATURES)), 0.5)
normalized[:, : len(mapping)] = ((values - values.min()) / span.where(span > 0)).fillna(0.5).to_numpy()
names = [str(name) for name in df[CAR]]
n_faces = len(names)

title = "Car Performance Comparison · chernoff-basic · python · pygal · anyplot.ai"
title_size = round(66 * min(1.0, 67 / len(title)))

# Data units are plot pixels (y up), so circles stay round; the plot area is sized to match
PLOT_W, PLOT_H = 3080, 1519  # the plot area pygal lays out for the margins below
cols = min(n_faces, 6)
rows = int(np.ceil(n_faces / cols))
cell_w = PLOT_W / cols
key_cols, key_font, key_line = 2, 50, 78
key_rows = int(np.ceil(len(mapping) / key_cols))
key_h = key_line * (key_rows + 1) + 40
label_size = round(min(56, max(24, cell_w * 0.09)))
face_size = min(cell_w * 0.92 / 0.9, ((PLOT_H - key_h - 60) / rows - label_size * 2.4) / 1.1)
row_h = face_size * 1.1 + label_size * 2.4
line_w = max(4.0, face_size / 50)


def ellipse(cx, cy, rx, ry, n=72):
    t = np.linspace(0, 2 * np.pi, n + 1)
    return [(float(cx + rx * np.cos(a)), float(cy + ry * np.sin(a))) for a in t]


def text_point(x, y, text):
    """A (point, text) pair that pygal prints through a value formatter."""
    return (float(x) - label_size, float(y)), text  # pygal nudges a printed value right by one font size


outlines, strokes, pupil_sets = [], [], []  # (name, points, color[, dot size]) per face
labels, hovers = [], []
for i, (name, feature) in enumerate(zip(names, normalized, strict=True)):
    color = IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]
    cx = (i % cols + 0.5) * cell_w
    cy = PLOT_H - 30 - (i // cols) * row_h - face_size * 0.6

    # Facial feature parameters, each driven by one normalized variable and sized to its face
    face_rx = face_size * (0.6 + feature[0] * 0.4) * 0.45
    face_ry = face_size * (0.6 + feature[1] * 0.4) * 0.55
    eye_r = face_rx * (0.12 + feature[2] * 0.14)
    eye_dx = face_rx * (0.3 + feature[3] * 0.15)
    mouth_curve = face_ry * (-0.25 + feature[4] * 0.5)
    nose_length = face_ry * (0.15 + feature[5] * 0.25)
    brow_slant = -20 + feature[6] * 40

    eye_y = cy + face_ry * 0.2
    brow_len = eye_r * 2.2
    brow_y = eye_y + eye_r + face_ry * 0.08
    slant = np.tan(np.radians(brow_slant)) * brow_len * 0.5
    mouth_y = cy - face_ry * 0.45
    mouth_w = face_rx * 0.55

    parts = []  # the ink features of this face, one polyline each; None breaks the line
    pupils = []
    for side in (-1, 1):
        eye_x = cx + side * eye_dx
        parts.append(ellipse(eye_x, eye_y, eye_r, eye_r, 36))
        # Eyebrows mirror each other so the face stays symmetric
        parts.append([(eye_x - brow_len * 0.5, brow_y - side * slant), (eye_x + brow_len * 0.5, brow_y + side * slant)])
        pupils.append((float(eye_x), float(eye_y)))
    parts.append([(cx, cy + nose_length * 0.3), (cx, cy - nose_length * 0.5)])
    t = np.linspace(0, 1, 24)  # quadratic curve of the mouth, its middle pulled by mouth_curve
    parts.append([(cx + mouth_w * (2 * u - 1), mouth_y + 2 * u * (1 - u) * mouth_curve) for u in t])
    features = [pt for part in parts for pt in (*part, None)]

    outlines.append((f"{name} outline", ellipse(cx, cy, face_rx, face_ry), color))
    strokes.append((f"{name} features", features, INK))
    pupil_sets.append((f"{name} pupils", pupils, INK, max(6, eye_r * 0.4)))
    labels.append(text_point(cx, cy - face_size * 0.55 - label_size * 1.1, name))
    hover = "; ".join(f"{metric} = {df[metric].iloc[i]}" for _, metric in mapping)
    hovers.append({"value": (float(cx), float(cy)), "label": f"{name}: {hover}", "node": {"r": face_rx, "opacity": 0}})

# Feature key: which variable drives which facial feature
key_top = key_h - 30
keys = [text_point(PLOT_W / 2, key_top, "Feature key")]
for i, (feature_name, metric) in enumerate(mapping):
    x = PLOT_W * (0.27 if i % key_cols == 0 else 0.73)
    keys.append(text_point(x, key_top - key_line * (1 + i // key_cols), f"{feature_name} = {metric}"))

colors = [o[2] for o in outlines] + [INK] * (len(strokes) + len(pupil_sets)) + [INK] * (1 + len(labels) + len(keys))
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=tuple(colors),
    value_colors=tuple(colors),
    title_font_size=title_size,
    value_font_size=label_size,
    opacity="0.3",
    opacity_hover="0.5",
    stroke_opacity="1",
    stroke_opacity_hover="1",
    stroke_width=line_w,
    font_family="DejaVu Sans, sans-serif",
)

chart = pygal.XY(
    width=WIDTH,
    height=HEIGHT,
    style=custom_style,
    title=title,
    show_legend=False,
    show_x_guides=False,
    show_y_guides=False,
    show_x_labels=False,
    show_y_labels=False,
    xrange=(0, PLOT_W),
    range=(0, PLOT_H),
    margin=30,
    margin_top=190,
    margin_left=60,
    margin_right=60,
    margin_bottom=30,
    spacing=0,
    css=["file://style.css", "file://graph.css", "inline:.value { text-anchor: middle; }"],
    print_values=True,
    no_data_text="",
)
chart._fill = lambda values: values  # a closed outline fills its own shape, not the area down to the axis
# Only the text series below print values, so every drawing series gets an empty formatter
for name, points, _ in outlines:
    chart.add(name, points, fill=True, show_dots=False, formatter=lambda _: "")
for name, points, _ in strokes:
    chart.add(name, points, show_dots=False, allow_interruptions=True, formatter=lambda _: "")
for name, points, _, dot in pupil_sets:
    chart.add(name, points, stroke=False, dots_size=dot, formatter=lambda _: "")
chart.add("hover", hovers, stroke=False, show_dots=True, formatter=lambda _: "")
for point, text in labels + keys:
    chart.add(
        text,
        [{"value": point, "node": {"r": 1, "opacity": 0}}],
        stroke=False,
        show_dots=True,
        formatter=lambda _, t=text: t,
    )

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
