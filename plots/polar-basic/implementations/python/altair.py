"""anyplot.ai
polar-basic: Basic Polar Chart
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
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
RING_COUNT = 4  # about this many rings, each labelled at a round distance
ANGLE_LABEL_STEP = 45  # an angular label every 45 degrees
RING_LABEL_ANGLE = 15  # ring numbers stand on this ray: it runs through the door gap, clear of the wall points
ROOM = {"left": -1.9, "right": 2.2, "back": -1.3, "front": 2.4}  # invented room, robot at the origin (m)
DOOR = (0.3, 1.0)  # door gap in the front wall, x range (m)
BEHIND_DOOR = 3.5  # wall behind the door, y (m)

# Columns: set these to your table's column names
THETA = "Angle (°)"  # role: theta
RADIUS = "Distance (m)"  # role: radius

# Data: replace this block with your own table, for example df = pd.read_csv("scan.csv")
np.random.seed(42)
angles = np.arange(0, 360, 5)  # 0 deg is the robot's front, angles grow clockwise
dx, dy = np.sin(np.deg2rad(angles)), np.cos(np.deg2rad(angles))
with np.errstate(divide="ignore", invalid="ignore"):
    t_x = np.where(dx > 0, ROOM["right"] / dx, np.where(dx < 0, ROOM["left"] / dx, np.inf))
    t_y = np.where(dy > 0, ROOM["front"] / dy, np.where(dy < 0, ROOM["back"] / dy, np.inf))
    through_door = (t_y < t_x) & (dy > 0) & (np.abs(t_y * dx) > DOOR[0]) & (np.abs(t_y * dx) < DOOR[1])
    wall_behind = np.where(dy > 0, BEHIND_DOOR / dy, np.inf)
distance = np.where(through_door, wall_behind, np.minimum(t_x, t_y)) + np.random.randn(len(angles)) * 0.015
df = pd.DataFrame({THETA: angles, RADIUS: distance})

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
theta_field = THETA.translate(ESCAPE)
radius_field = RADIUS.translate(ESCAPE)

# Polar to Cartesian: the first angle points up and the angle grows clockwise; the center is 0
CYCLE = 360
df = df.sort_values(THETA)
angle = np.pi / 2 - 2 * np.pi * df[THETA] / CYCLE
points_df = df.assign(x=df[RADIUS] * np.cos(angle), y=df[RADIUS] * np.sin(angle))

# Concentric radial gridlines at a round step, the last one beyond the largest distance
raw_step = df[RADIUS].max() / RING_COUNT
magnitude = 10 ** np.floor(np.log10(raw_step))
ring_step = magnitude * min([1, 2, 5, 10], key=lambda m: abs(m - raw_step / magnitude))  # a round step
grid_values = np.arange(1, np.ceil(df[RADIUS].max() / ring_step) + 1) * ring_step
max_radius = grid_values.max()
turn = np.linspace(0, 2 * np.pi, 181)
grid_df = pd.DataFrame(
    [
        {"x": g * np.cos(t), "y": g * np.sin(t), "ring": i, "order": j}
        for i, g in enumerate(grid_values)
        for j, t in enumerate(turn)
    ]
)

# Angular spokes and labels at regular steps
label_degrees = np.arange(0, CYCLE, ANGLE_LABEL_STEP)
label_angle = np.pi / 2 - 2 * np.pi * label_degrees / CYCLE
label_radius = max_radius * 1.1
spoke_df = pd.DataFrame(
    {"xend": max_radius * np.cos(label_angle), "yend": max_radius * np.sin(label_angle), "x": 0.0, "y": 0.0}
)
label_df = pd.DataFrame(
    {
        "label": [f"{d}°" for d in label_degrees],
        "x": label_radius * np.cos(label_angle),
        "y": label_radius * np.sin(label_angle),
    }
)

# Radial scale labels: every ring, each number right beside its ring along one ray
ring_angle = np.pi / 2 - np.deg2rad(RING_LABEL_ANGLE)
ring_df = pd.DataFrame(
    {
        "label": [f"{v:g} m" for v in grid_values],
        "x": grid_values * np.cos(ring_angle),
        "y": grid_values * np.sin(ring_angle),
    }
)

# Shared square domain; the x-domain is widened by the view's aspect so circles stay round
outer_extent = label_radius * 1.08
VIEW_ASPECT = 1.0304
X_SCALE = alt.Scale(domain=[-outer_extent * VIEW_ASPECT, outer_extent * VIEW_ASPECT])
Y_SCALE = alt.Scale(domain=[-outer_extent, outer_extent])
X = alt.X("x:Q", axis=None, scale=X_SCALE)
Y = alt.Y("y:Q", axis=None, scale=Y_SCALE)

# Hover selection: enlarges the nearest point and shows its tooltip in the HTML export
hover = alt.selection_point(on="pointerover", nearest=True, fields=[THETA], empty=False)

circles = (
    alt.Chart(grid_df)
    .mark_line(strokeWidth=1.2, opacity=0.25, color=INK_SOFT)
    .encode(x=X, y=Y, detail="ring:N", order="order:O")
)
spokes = (
    alt.Chart(spoke_df)
    .mark_rule(strokeWidth=1.2, opacity=0.25, color=INK_SOFT)
    .encode(x=X, y=Y, x2="xend:Q", y2="yend:Q")
)
labels = alt.Chart(label_df).mark_text(fontSize=16, fontWeight="bold", color=INK).encode(x=X, y=Y, text="label:N")
ring_labels = (
    alt.Chart(ring_df)
    .mark_text(fontSize=14, fontStyle="italic", color=INK_MUTED, align="left", dx=6, dy=-8)
    .encode(x=X, y=Y, text="label:N")
)
points = (
    alt.Chart(points_df)
    .mark_point(filled=True, size=30, opacity=0.95, color=IMPRINT_PALETTE[0], stroke=PAGE_BG, strokeWidth=0.6)
    .encode(
        x=X,
        y=Y,
        size=alt.condition(hover, alt.value(120), alt.value(30)),
        tooltip=[
            alt.Tooltip(theta_field, type="quantitative", title=THETA, format=".0f"),
            alt.Tooltip(radius_field, type="quantitative", title=RADIUS, format=".2f"),
        ],
    )
    .add_params(hover)
)

chart = (
    alt.layer(circles, spokes, points, labels, ring_labels)
    .properties(
        background=PAGE_BG,
        width=600,
        height=600,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        title=alt.Title(
            text="Robot Laser Scan, Distance (m) · polar-basic · python · altair · anyplot.ai",
            fontSize=13,
            anchor="middle",
        ),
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
