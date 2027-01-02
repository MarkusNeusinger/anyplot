"""anyplot.ai
bar-3d-categorical: 3D Bar Chart for Categorical Comparison
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-21
"""

import os
import sys


_here = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or os.getcwd()) != _here]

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
LID_INK = "#1A1A17"  # value labels sit on the light lids in both themes

# Imprint palette: all eight positions, one per education level in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: oblique view, bar spacing and canvas
AZIMUTH, ELEVATION = np.radians(45), np.radians(30)
GAP = 0.15  # free space on each side of a bar, in grid cells
TITLE = "bar-3d-categorical · python · altair · anyplot.ai"
CHART_W, CHART_H = 800, 450  # the whole chart; "fit" shrinks the view by the title
VIEW_W, VIEW_H = 780, 397  # the view left after padding and title, in chart units
POLYGON, LINE = "Polygon", "LineString"
SIZE_TICK, SIZE_AXIS, SIZE_VALUE = 10, 12, 9


# Short helpers, all pure math or layout
def shade(hex_color, amount):
    """Mix a color toward white (amount > 0) or black (amount < 0)."""
    rgb = np.array([int(hex_color[k : k + 2], 16) for k in (1, 3, 5)], dtype=float)
    rgb = rgb + (255 - rgb) * amount if amount > 0 else rgb * (1 + amount)
    return "#" + "".join(f"{int(round(v)):02X}" for v in rgb)


def inside(pt, ring):
    """Ray-casting test: is the point inside the polygon ring?"""
    hit = False
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1], strict=True):
        if (y1 > pt[1]) != (y2 > pt[1]) and pt[0] < (x2 - x1) * (pt[1] - y1) / (y2 - y1) + x1:
            hit = not hit
    return hit


def feature(kind, points, **props):
    ring = [list(map(float, p)) for p in points]
    coords = [ring + ring[:1]] if kind == POLYGON else ring
    return {"type": "Feature", "geometry": {"type": kind, "coordinates": coords}, "properties": props}


# Columns: set these to your table's column names
AGE_GROUP = "Age group"  # role: x_category
EDUCATION = "Education level"  # role: y_category
SCORE = "Satisfaction score (0–100)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("survey.csv")
rng = np.random.default_rng(42)
age_groups = ["18–24", "25–34", "35–44", "45–54", "55–64"]
base_scores = {
    "High School": [62, 68, 71, 74, 70],
    "Bachelor's": [70, 75, 78, 76, 73],
    "Master's": [74, 79, 82, 80, 77],
    "Doctorate": [76, 81, 85, 83, 79],
}
df = pd.DataFrame(
    {
        AGE_GROUP: age_groups * len(base_scores),
        EDUCATION: [edu for edu in base_scores for _ in age_groups],
        SCORE: np.round(np.concatenate(list(base_scores.values())) + rng.uniform(-1.5, 1.5, 20), 1),
    }
)

# Plot: reads only df and the constants above
ages = list(dict.fromkeys(df[AGE_GROUP]))
edus = list(dict.fromkeys(df[EDUCATION]))
n_i, n_j = len(ages), len(edus)
edu_color = {edu: IMPRINT_PALETTE[k % len(IMPRINT_PALETTE)] for k, edu in enumerate(edus)}

# Value axis: a round top above the largest score and five to six ticks
raw_top = df[SCORE].max() * 1.05
step = 2 * 10 ** np.floor(np.log10(raw_top))
score_top = np.ceil(raw_top / step) * step
ticks = np.arange(0, score_top + step / 2, step)
z_per_score = np.cos(ELEVATION) * 0.27 * (n_i + n_j) / score_top


def project(i, j, z=0.0):
    """Grid cell (i along the right front edge, j along the left) and height to the screen plane."""
    return (
        i * np.cos(AZIMUTH) - j * np.sin(AZIMUTH),
        (i * np.sin(AZIMUTH) + j * np.cos(AZIMUTH)) * np.sin(ELEVATION) + z * z_per_score,
    )


# One bar per cell, painted from the farthest to the nearest
cells = [
    (ages.index(a), edus.index(e), a, e, s)
    for a, e, s in zip(df[AGE_GROUP], df[EDUCATION], df[SCORE], strict=True)
    if pd.notna(s)
]
cells.sort(key=lambda c: -(c[0] + c[1]))
bars = []
for i, j, age, edu, score in cells:
    i0, i1, j0, j1 = i + GAP, i + 1 - GAP, j + GAP, j + 1 - GAP
    base = edu_color[edu]
    faces = [
        ([project(i0, j0, score), project(i1, j0, score), project(i1, j1, score), project(i0, j1, score)], 0.45),
        ([project(i0, j0), project(i0, j1), project(i0, j1, score), project(i0, j0, score)], 0.0),
        ([project(i0, j0), project(i1, j0), project(i1, j0, score), project(i0, j0, score)], -0.28),
    ]
    bars.append({"i": i, "j": j, "age": age, "edu": edu, "score": score, "faces": faces, "base": base})

shapes = [
    feature(
        POLYGON, ring, fill=shade(b["base"], tone), stroke=PAGE_BG, age=b["age"], edu=b["edu"], score=float(b["score"])
    )
    for b in bars
    for ring, tone in b["faces"]
]

# Floor grid, back-wall guides, frame edges and the value axis at the left corner
grid = [feature("LineString", [project(i, 0), project(i, n_j)]) for i in range(n_i + 1)]
grid += [feature("LineString", [project(0, j), project(n_i, j)]) for j in range(n_j + 1)]
grid += [feature("LineString", [project(0, n_j, t), project(n_i, n_j, t)]) for t in ticks[1:]]
axis = [feature("LineString", [project(0, n_j, 0), project(0, n_j, score_top)])]
axis += [
    feature("LineString", [project(0, n_j, t), (project(0, n_j, t)[0] - 0.14, project(0, n_j, t)[1])]) for t in ticks
]
axis += [feature("LineString", [project(0, n_j), project(0, 0), project(n_i, 0)])]

# Tick labels, axis titles and lid values (a lid value stays out where a nearer bar covers it)
tick_rows = [(project(0, n_j, t)[0] - 0.22, project(0, n_j, t)[1], f"{t:g}") for t in ticks]
age_rows = [(*project(k + 0.5, -0.6), a) for k, a in enumerate(ages)]
edu_rows = [(*project(-0.6, k + 0.5), e) for k, e in enumerate(edus)]
age_title = [(*project(n_i / 2, -1.5), AGE_GROUP)]
edu_title = [(*project(-1.5, n_j / 2), EDUCATION)]
score_title = [(project(0, n_j)[0] - 1.05, project(0, n_j, score_top / 2)[1], SCORE)]

# Legend box to the right of the floor, clear of every bar
leg_x = project(n_i, 0)[0] + 1.0
leg_top = project(n_i / 2, n_j, score_top)[1]
row_h = 0.55
leg_h = 0.5 + row_h * (len(edus) + 0.6)
legend = [
    feature(
        POLYGON,
        [(leg_x, leg_top), (leg_x + 2.3, leg_top), (leg_x + 2.3, leg_top - leg_h), (leg_x, leg_top - leg_h)],
        fill=ELEVATED_BG,
        stroke=INK_SOFT,
    )
]
legend_rows = [(leg_x + 0.2, leg_top - 0.35, EDUCATION)]
for k, edu in enumerate(edus):
    y = leg_top - 0.35 - row_h * (k + 1.1)
    sw = [(leg_x + 0.2, y - 0.14), (leg_x + 0.48, y - 0.14), (leg_x + 0.48, y + 0.14), (leg_x + 0.2, y + 0.14)]
    legend.append(feature(POLYGON, sw, fill=edu_color[edu], stroke=edu_color[edu]))
    legend_rows.append((leg_x + 0.62, y, edu))

# Projection that fits every anchor point into the view, centered
anchors = [p for f in shapes + grid + axis + legend for p in np.array(f["geometry"]["coordinates"]).reshape(-1, 2)]
anchors += [(x, y) for x, y, _ in tick_rows + age_rows + edu_rows + age_title + edu_title + score_title + legend_rows]
xs, ys = zip(*anchors, strict=True)
x_lo, x_hi, y_lo, y_hi = min(xs) - 0.7, max(xs) + 1.0, min(ys) - 0.4, max(ys) + 0.4
k_px = min(VIEW_W / (x_hi - x_lo), VIEW_H / (y_hi - y_lo))
tx = VIEW_W / 2 + k_px * -(x_lo + x_hi) / 2
ty = VIEW_H / 2 + k_px * (y_lo + y_hi) / 2

# Lid values: test the text box against every nearer bar
value_rows = []
half_w = 4 * 0.6 * SIZE_VALUE / k_px / 2
half_h = SIZE_VALUE * 0.7 / k_px / 2
for n, b in enumerate(bars):
    lid = b["faces"][0][0]
    cx, cy = np.mean([p[0] for p in lid]), np.mean([p[1] for p in lid])
    probes = [(cx + dx * half_w, cy + dy * half_h) for dx in (-1, 0, 1) for dy in (-1, 0, 1)]
    nearer = [o for o in bars[n + 1 :] if o["i"] + o["j"] < b["i"] + b["j"]]
    if not any(inside(p, ring) for o in nearer for ring, _ in o["faces"] for p in probes):
        value_rows.append((cx, cy, f"{b['score']:.1f}"))


def lines(features, **mark):
    return alt.Chart(alt.Data(values=features)).mark_geoshape(filled=False, **mark)


def polygons(features, tooltip=None):
    return (
        alt.Chart(alt.Data(values=features))
        .mark_geoshape(strokeWidth=0.8)
        .encode(
            fill=alt.Fill("properties.fill:N", scale=None),
            stroke=alt.Stroke("properties.stroke:N", scale=None),
            tooltip=tooltip if tooltip else alt.value(None),
        )
    )


def texts(rows, **mark):
    data = pd.DataFrame(rows, columns=["x", "y", "label"])
    return (
        alt.Chart(data)
        .mark_text(**mark)
        .encode(longitude=alt.Longitude("x:Q"), latitude=alt.Latitude("y:Q"), text=alt.Text("label:N"))
    )


tip = [
    alt.Tooltip("properties.age:N", title=AGE_GROUP),
    alt.Tooltip("properties.edu:N", title=EDUCATION),
    alt.Tooltip("properties.score:Q", title=SCORE, format=".1f"),
]
edge_deg = float(np.degrees(np.arctan2(np.sin(AZIMUTH) * np.sin(ELEVATION), np.cos(AZIMUTH))))
chart = (
    alt.layer(
        lines(grid, stroke=INK_SOFT, strokeOpacity=0.35, strokeWidth=0.8),
        lines(axis, stroke=INK_SOFT, strokeWidth=1.2),
        polygons(shapes, tooltip=tip),
        polygons(legend),
        texts(tick_rows, align="right", baseline="middle", fontSize=SIZE_TICK, color=INK_SOFT),
        texts(age_rows, align="center", baseline="top", fontSize=SIZE_TICK, color=INK_SOFT),
        texts(edu_rows, align="center", baseline="top", fontSize=SIZE_TICK, color=INK_SOFT),
        texts(
            age_title, align="center", baseline="middle", fontSize=SIZE_AXIS, color=INK, angle=(360 - edge_deg) % 360
        ),
        texts(edu_title, align="center", baseline="middle", fontSize=SIZE_AXIS, color=INK, angle=edge_deg),
        texts(score_title, align="center", baseline="middle", fontSize=SIZE_AXIS, color=INK, angle=270),
        texts(value_rows, align="center", baseline="middle", fontSize=SIZE_VALUE, fontWeight="bold", color=LID_INK),
        texts(legend_rows[:1], align="left", baseline="middle", fontSize=SIZE_AXIS, color=INK),
        texts(legend_rows[1:], align="left", baseline="middle", fontSize=SIZE_TICK, color=INK_SOFT),
    )
    .project(type="identity", reflectY=True, scale=float(k_px), translate=[float(tx), float(ty)])
    .properties(
        width=CHART_W,
        height=CHART_H,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        title=alt.Title(TITLE, fontSize=16, color=INK, anchor="start"),
        background=PAGE_BG,
    )
    .configure_view(fill=PAGE_BG, stroke=None)
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")

# Pad (never crop) to the canonical landscape canvas
TW, TH = 3200, 1800
img = Image.open(f"plot-{THEME}.png").convert("RGB")
if img.size != (TW, TH):
    scale = min(1.0, TW / img.width, TH / img.height)
    img = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
    canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    canvas.paste(img, ((TW - img.width) // 2, (TH - img.height) // 2))
    canvas.save(f"plot-{THEME}.png")
