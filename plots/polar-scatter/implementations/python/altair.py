"""anyplot.ai
polar-scatter: Polar Scatter Plot
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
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

# Imprint palette: all eight positions, one per category in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
COMPASS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]  # one name per 45° of bearing
ANGULAR_STEP = 360 // len(COMPASS)  # degrees between spokes and angle labels
RING_COUNT = 4  # radial gridlines

# Columns: set these to your table's column names
THETA = "Wind direction (°)"  # role: theta
RADIUS = "Wind speed (m/s)"  # role: radius
CATEGORY = "Time of day"  # role: category

# Data: replace this block with your own table, for example df = pd.read_csv("wind.csv")
np.random.seed(42)
n_points = 120
n_third = n_points // 3
angles_nw = np.random.normal(315, 25, n_third)  # north-westerly winds
angles_se = np.random.normal(135, 30, n_third)  # south-easterly winds
angles_other = np.random.uniform(0, 360, n_points - 2 * n_third)
speeds = np.zeros(n_points)
speeds[:n_third] = np.random.gamma(4, 2.5, n_third)  # NW: stronger
speeds[n_third : 2 * n_third] = np.random.gamma(3, 2, n_third)  # SE: moderate
speeds[2 * n_third :] = np.random.gamma(2, 1.5, n_points - 2 * n_third)  # other: weaker
df = pd.DataFrame(
    {
        THETA: np.concatenate([angles_nw, angles_se, angles_other]) % 360,
        RADIUS: np.clip(speeds, 1, 20),
        CATEGORY: ["Morning"] * n_third + ["Afternoon"] * n_third + ["Evening"] * (n_points - 2 * n_third),
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})

# Polar to Cartesian: theta is a compass bearing, 0° at north, increasing clockwise
bearing = np.deg2rad(df[THETA].to_numpy())
points_df = df.assign(x=df[RADIUS].to_numpy() * np.sin(bearing), y=df[RADIUS].to_numpy() * np.cos(bearing))

# Ring spacing: the smallest "nice" step that fits RING_COUNT rings around the largest value
raw_step = df[RADIUS].max() / RING_COUNT
magnitude = 10 ** np.floor(np.log10(raw_step))
step = next(m * magnitude for m in (1, 2, 2.5, 5, 10) if m * magnitude >= raw_step)
ring_total = (
    int(np.floor(df[RADIUS].max() / step)) + 1
)  # one ring past the largest value keeps every marker inside the rim
radii = step * np.arange(1, ring_total + 1)
rim = radii[-1]
extent = rim * 1.3

ring_angles = np.linspace(0, 2 * np.pi, 181)
rings_df = pd.DataFrame(
    [
        {"x": r * np.sin(t), "y": r * np.cos(t), "ring": float(r), "order": i}
        for r in radii
        for i, t in enumerate(ring_angles)
    ]
)

spoke_bearings = np.arange(0, 360, ANGULAR_STEP)
spokes_df = pd.DataFrame(
    [
        {"x": s * rim * np.sin(np.deg2rad(b)), "y": s * rim * np.cos(np.deg2rad(b)), "spoke": int(b), "order": k}
        for b in spoke_bearings
        for k, s in enumerate((0, 1))
    ]
)

angle_labels_df = pd.DataFrame(
    {
        "x": 1.22 * rim * np.sin(np.deg2rad(spoke_bearings)),
        "y": 1.13 * rim * np.cos(np.deg2rad(spoke_bearings)),
        "label": [f"{COMPASS[i]} ({b}°)" for i, b in enumerate(spoke_bearings)],
    }
)
label_bearing = np.deg2rad(247.5)  # bearing halfway between SW and W, a sparse sector clear of the markers
label_radii = radii + 0.05 * rim  # just outside each ring
radius_labels_df = pd.DataFrame(
    {
        "x": label_radii * np.sin(label_bearing),
        "y": label_radii * np.cos(label_bearing),
        "label": [f"{r:g}" for r in radii],
    }
)

CANVAS = 600  # whole chart, title and legend included; the 4x save makes 2400 px
LEGEND_ROOM = 90  # bottom padding reserved for the free-standing legend
VIEW_W = CANVAS - 20  # fit leaves the full width, minus the 10 px padding on each side, to the view
VIEW_H = 460  # view height left by the fit after the title block and LEGEND_ROOM
LEGEND_WIDTH = 245  # measured width of the horizontal legend box, used to centre it under the disc
# x spans wider than y by the view's aspect, so the rings stay circles
domain = alt.Scale(domain=[-extent * VIEW_W / VIEW_H, extent * VIEW_W / VIEW_H])
domain_y = alt.Scale(domain=[-extent, extent])
grid_rings = (
    alt.Chart(rings_df)
    .mark_line(strokeWidth=1.2, opacity=0.35, color=INK_SOFT)
    .encode(
        x=alt.X("x:Q", axis=None, scale=domain),
        y=alt.Y("y:Q", axis=None, scale=domain_y),
        detail="ring:N",
        order="order:Q",
    )
)
grid_spokes = (
    alt.Chart(spokes_df)
    .mark_line(strokeWidth=1.2, opacity=0.35, color=INK_SOFT)
    .encode(
        x=alt.X("x:Q", axis=None, scale=domain),
        y=alt.Y("y:Q", axis=None, scale=domain_y),
        detail="spoke:N",
        order="order:Q",
    )
)
angle_text = (
    alt.Chart(angle_labels_df)
    .mark_text(fontSize=14, fontWeight="bold", color=INK_SOFT)
    .encode(x=alt.X("x:Q", axis=None, scale=domain), y=alt.Y("y:Q", axis=None, scale=domain_y), text="label:N")
)
radius_text = (
    alt.Chart(radius_labels_df)
    .mark_text(fontSize=12, color=INK_SOFT)
    .encode(x=alt.X("x:Q", axis=None, scale=domain), y=alt.Y("y:Q", axis=None, scale=domain_y), text="label:N")
)

points = (
    alt.Chart(points_df)
    .mark_point(size=110, filled=True, opacity=0.75, stroke=PAGE_BG, strokeWidth=0.6)
    .encode(
        x=alt.X("x:Q", axis=None, scale=domain),
        y=alt.Y("y:Q", axis=None, scale=domain_y),
        color=alt.Color(
            CATEGORY.translate(ESCAPE),
            type="nominal",
            title=CATEGORY,
            sort=None,
            scale=alt.Scale(range=IMPRINT_PALETTE),
        ),
        tooltip=[
            alt.Tooltip(THETA.translate(ESCAPE), type="quantitative", title=THETA, format=".1f"),
            alt.Tooltip(RADIUS.translate(ESCAPE), type="quantitative", title=RADIUS, format=".1f"),
            alt.Tooltip(CATEGORY.translate(ESCAPE), type="nominal", title=CATEGORY),
        ],
    )
)

# Style
chart = (
    alt.layer(grid_rings, grid_spokes, angle_text, radius_text, points)
    .properties(
        width=CANVAS,
        height=CANVAS,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding={"left": 10, "right": 10, "top": 10, "bottom": LEGEND_ROOM},
        background=PAGE_BG,
        title=alt.Title(
            "polar-scatter · python · altair · anyplot.ai",
            subtitle=f"Radius: {RADIUS} · angle: {THETA}, compass bearing clockwise from north",
            fontSize=20,
            subtitleFontSize=13,
            anchor="middle",
            color=INK,
            subtitleColor=INK_SOFT,
        ),
    )
    .configure_view(strokeWidth=0, fill=PAGE_BG)
    .configure_legend(
        titleFontSize=14,
        labelFontSize=13,
        symbolSize=160,
        orient="none",
        legendX=VIEW_W / 2 - LEGEND_WIDTH / 2,
        legendY=VIEW_H + 15,
        direction="horizontal",
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        titleColor=INK,
        labelColor=INK_SOFT,
        padding=6,
    )
    .interactive()
)

chart.save(f"plot-{THEME}.png", scale_factor=4.0)
TARGET = (2400, 2400)
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != TARGET:
    _scale = min(1.0, TARGET[0] / _img.width, TARGET[1] / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", TARGET, PAGE_BG)
    _canvas.paste(_img, ((TARGET[0] - _img.width) // 2, (TARGET[1] - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
chart.save(f"plot-{THEME}.html")
