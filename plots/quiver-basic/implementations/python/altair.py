""" anyplot.ai
quiver-basic: Basic Quiver Plot
Library: altair 6.3.0 | Python 3.14.11
Quality: 83/100 | Updated: 2027-01-02
"""

import os

import altair as alt
import numpy as np
import pandas as pd


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp for marks (position, hex), low -> high
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
MAX_LENGTH = 0.77  # longest arrow, as a share of the grid spacing; every other arrow scales from it
STROKE = 2.2  # one stroke width for every arrow
HEAD_SHARE = 0.35  # arrowhead size as a share of the arrow length
HEAD_ANGLE = 0.4  # half-opening of the arrowhead, in radians
VIEW_ASPECT = 0.86  # plot area height over width under the fit layout: equal units on x and y
MARGIN_STEPS = 0.4  # empty border beyond the arrows, in grid spacings

# Columns: set these to your table's column names
X = "X position (km)"  # role: x
Y = "Y position (km)"  # role: y
U = "Horizontal component (u)"  # role: u
V = "Vertical component (v)"  # role: v
MAGNITUDE = "Magnitude"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("field.csv")
# 15x15 grid with a circular rotation field (u = -y, v = x)
grid = np.linspace(-2, 2, 15)
gx, gy = np.meshgrid(grid, grid)
df = pd.DataFrame({X: gx.flatten(), Y: gy.flatten()})
df[U] = -df[Y]
df[V] = df[X]

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
magnitude = np.hypot(df[U], df[V])
step = np.diff(np.sort(df[X].unique())).min()

# The zero vector has no direction, so it is left out of the arrows
moving = magnitude > 0
safe = magnitude.where(moving, 1.0)
unit_u = df[U] / safe
unit_v = df[V] / safe

# Arrow length strictly proportional to magnitude on one shared scale
length = magnitude / magnitude.max() * MAX_LENGTH * step
x2 = df[X] + unit_u * length
y2 = df[Y] + unit_v * length

# Shaft plus two arrowhead strokes per vector, as one table of segments
angle = np.arctan2(unit_v, unit_u)
head = length * HEAD_SHARE
segments = [(df[X], df[Y], x2, y2)]
for sign in (-1, 1):
    segments.append(
        (x2, y2, x2 - head * np.cos(angle + sign * HEAD_ANGLE), y2 - head * np.sin(angle + sign * HEAD_ANGLE))
    )
arrows = pd.concat(
    [pd.DataFrame({"x": a, "y": b, "x2": c, "y2": d, MAGNITUDE: magnitude})[moving] for a, b, c, d in segments],
    ignore_index=True,
)

# Equal units on both axes: the view ends shortly beyond the arrows on all four sides
x_lo, x_hi = arrows[["x", "x2"]].min().min(), arrows[["x", "x2"]].max().max()
y_lo, y_hi = arrows[["y", "y2"]].min().min(), arrows[["y", "y2"]].max().max()
half_x = max((x_hi - x_lo) / 2, (y_hi - y_lo) / 2 / VIEW_ASPECT) + MARGIN_STEPS * step
half_y = half_x * VIEW_ASPECT
x_mid, y_mid = (x_lo + x_hi) / 2, (y_lo + y_hi) / 2

lo, hi = magnitude.min(), magnitude.max()
chart = (
    alt.Chart(arrows)
    .mark_rule(strokeWidth=STROKE)
    .encode(
        x=alt.X("x:Q", title=X, scale=alt.Scale(domain=[x_mid - half_x, x_mid + half_x])),
        y=alt.Y("y:Q", title=Y, scale=alt.Scale(domain=[y_mid - half_y, y_mid + half_y])),
        x2="x2:Q",
        y2="y2:Q",
        color=alt.Color(
            MAGNITUDE.translate(ESCAPE),
            type="quantitative",
            title=MAGNITUDE,
            scale=alt.Scale(
                domain=[lo + p * (hi - lo) for p, _ in SEQ_MARKS], range=[c for _, c in SEQ_MARKS], interpolate="rgb"
            ),
            legend=alt.Legend(
                titleFontSize=10,
                labelFontSize=10,
                padding=8,
                orient="bottom",
                direction="horizontal",
                gradientLength=300,
                gradientThickness=12,
                titleAnchor="middle",
            ),
        ),
        tooltip=[
            alt.Tooltip("x:Q", title=X, format=".2f"),
            alt.Tooltip("y:Q", title=Y, format=".2f"),
            alt.Tooltip(MAGNITUDE.translate(ESCAPE), type="quantitative", title=MAGNITUDE, format=".2f"),
        ],
    )
    .properties(
        width=600,
        height=600,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title("quiver-basic · python · altair · anyplot.ai", fontSize=16, anchor="middle"),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        labelFontSize=10,
        titleFontSize=12,
        labelColor=INK_SOFT,
        titleColor=INK,
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.15,
    )
    .configure_title(color=INK)
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK)
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")
