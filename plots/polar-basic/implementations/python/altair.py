""" anyplot.ai
polar-basic: Basic Polar Chart
Library: altair 6.3.0 | Python 3.14.10
Quality: 84/100 | Updated: 2026-12-02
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
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: a single series uses the first position
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
CYCLE = 24  # theta is the hour of the day, one full turn per 24 hours
LABEL_STEP = 3  # an angular label every 3 hours
CENTER_OFFSET = 5  # radius units kept free at the center so low values are not squeezed into it

# Columns: set these to your table's column names
THETA = "Hour of day"  # role: theta
RADIUS = "Temperature (°C)"  # role: radius

# Data: replace this block with your own table, for example df = pd.read_csv("temperature.csv")
np.random.seed(42)
hours = np.arange(24)
df = pd.DataFrame({THETA: hours, RADIUS: 15 + 10 * np.sin((hours - 9) * np.pi / 12) + np.random.randn(24) * 1.5})

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
theta_field = THETA.translate(ESCAPE)
radius_field = RADIUS.translate(ESCAPE)

# Polar to Cartesian: the first hour points up and the angle grows clockwise
low = df[RADIUS].min()
df = df.sort_values(THETA)
angle = np.pi / 2 - 2 * np.pi * df[THETA] / CYCLE
r = df[RADIUS] - low + CENTER_OFFSET
points_df = df.assign(x=r * np.cos(angle), y=r * np.sin(angle))
path_df = pd.concat([points_df, points_df.iloc[[0]]], ignore_index=True)  # close the loop
path_df["order"] = np.arange(len(path_df))

# Concentric radial gridlines
max_radius = r.max() + 2
grid_radii = np.linspace(CENTER_OFFSET, max_radius, 5)
turn = np.linspace(0, 2 * np.pi, 101)
grid_df = pd.DataFrame(
    [
        {"x": g * np.cos(t), "y": g * np.sin(t), "ring": i, "order": j}
        for i, g in enumerate(grid_radii)
        for j, t in enumerate(turn)
    ]
)

# Angular spokes and labels at regular hour steps
label_hours = np.arange(0, CYCLE, LABEL_STEP)
label_angle = np.pi / 2 - 2 * np.pi * label_hours / CYCLE
label_radius = max_radius + 4
spoke_df = pd.DataFrame(
    {"xend": max_radius * np.cos(label_angle), "yend": max_radius * np.sin(label_angle), "x": 0.0, "y": 0.0}
)
label_df = pd.DataFrame(
    {
        "label": [f"{h:02d}:00" for h in label_hours],
        "x": label_radius * np.cos(label_angle),
        "y": label_radius * np.sin(label_angle),
    }
)

# Radial scale labels on two rings, at angles where the data path stays far from them
ring_angle = np.deg2rad([-80, 80])
ring_idx = [1, 3]
ring_df = pd.DataFrame(
    {
        "label": [f"{grid_radii[i] - CENTER_OFFSET + low:.0f}°C" for i in ring_idx],
        "x": grid_radii[ring_idx] * np.cos(ring_angle),
        "y": grid_radii[ring_idx] * np.sin(ring_angle),
    }
)

# Shared square domain; the x-domain is widened by the view's aspect so circles stay round
outer_extent = label_radius + 3
VIEW_ASPECT = 1.07
X_SCALE = alt.Scale(domain=[-outer_extent * VIEW_ASPECT, outer_extent * VIEW_ASPECT])
Y_SCALE = alt.Scale(domain=[-outer_extent, outer_extent])
X = alt.X("x:Q", axis=None, scale=X_SCALE)
Y = alt.Y("y:Q", axis=None, scale=Y_SCALE)

# Hover selection: enlarges the nearest point and shows its tooltip in the HTML export
hover = alt.selection_point(on="pointerover", nearest=True, fields=[THETA], empty=False)

circles = (
    alt.Chart(grid_df)
    .mark_line(strokeWidth=1.2, opacity=0.25, color=INK_SOFT, strokeDash=[4, 4])
    .encode(x=X, y=Y, detail="ring:N", order="order:O")
)
spokes = (
    alt.Chart(spoke_df)
    .mark_rule(strokeWidth=1.2, opacity=0.25, color=INK_SOFT)
    .encode(x=X, y=Y, x2="xend:Q", y2="yend:Q")
)
labels = alt.Chart(label_df).mark_text(fontSize=16, fontWeight="bold", color=INK).encode(x=X, y=Y, text="label:N")
ring_labels = (
    alt.Chart(ring_df).mark_text(fontSize=13, fontStyle="italic", color=INK_MUTED).encode(x=X, y=Y, text="label:N")
)
line = (
    alt.Chart(path_df)
    .mark_line(strokeWidth=3.5, color=IMPRINT_PALETTE[0], opacity=0.85)
    .encode(x=X, y=Y, order="order:O")
)
points = (
    alt.Chart(points_df)
    .mark_point(filled=True, size=200, opacity=0.95, color=IMPRINT_PALETTE[0], stroke=PAGE_BG, strokeWidth=1.2)
    .encode(
        x=X,
        y=Y,
        size=alt.condition(hover, alt.value(400), alt.value(200)),
        tooltip=[
            alt.Tooltip(theta_field, type="quantitative", title=THETA),
            alt.Tooltip(radius_field, type="quantitative", title=RADIUS, format=".1f"),
        ],
    )
    .add_params(hover)
)

chart = (
    alt.layer(circles, spokes, line, points, labels, ring_labels)
    .properties(
        background=PAGE_BG,
        width=600,
        height=600,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        title=alt.Title(text="polar-basic · python · altair · anyplot.ai", fontSize=18, anchor="middle"),
    )
    .configure_view(strokeWidth=0, fill=PAGE_BG)
    .configure_title(color=INK)
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)

# Pad-only safety net to the canonical 2400x2400 square; never crop
TW, TH = 2400, 2400
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")
