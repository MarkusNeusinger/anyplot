"""anyplot.ai
quiver-basic: Basic Quiver Plot
Library: altair 6.2.2 | Python 3.13.14
Quality: pending | Updated: 2026-07-24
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

# Imprint palette: first position is the brand color
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for marks (position, hex), low -> high
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
LENGTH_RANGE = (0.28, 0.77)  # shortest and longest arrow, as a share of the grid spacing
HEAD_SHARE = 0.35  # arrowhead size as a share of the arrow length
HEAD_ANGLE = 0.4  # half-opening of the arrowhead, in radians
VIEW_ASPECT = 1.17  # plot area height over width under the fit layout: equal units on x and y
MARGIN_STEPS = 2.1  # empty border around the grid, in grid spacings

# Columns: set these to your table's column names
X = "X position"  # role: x
Y = "Y position"  # role: y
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

# Unit direction (a zero vector points along +x, so it still draws a short stub)
safe = magnitude.where(magnitude > 0, 1.0)
unit_u = (df[U] / safe).where(magnitude > 0, 1.0)
unit_v = (df[V] / safe).where(magnitude > 0, 0.0)

# Arrow length rescaled into LENGTH_RANGE so weak vectors stay visible
share = magnitude / magnitude.max()
length = (LENGTH_RANGE[0] + share * (LENGTH_RANGE[1] - LENGTH_RANGE[0])) * step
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
    [pd.DataFrame({"x": a, "y": b, "x2": c, "y2": d, MAGNITUDE: magnitude}) for a, b, c, d in segments],
    ignore_index=True,
)

# Equal span on both axes so the rotation field renders as a circle
half = max(df[X].max() - df[X].min(), df[Y].max() - df[Y].min()) / 2 + MARGIN_STEPS * step
x_mid = (df[X].max() + df[X].min()) / 2
y_mid = (df[Y].max() + df[Y].min()) / 2

lo, hi = magnitude.min(), magnitude.max()
chart = (
    alt.Chart(arrows)
    .mark_rule()
    .encode(
        x=alt.X("x:Q", title=X, scale=alt.Scale(domain=[x_mid - half, x_mid + half])),
        y=alt.Y("y:Q", title=Y, scale=alt.Scale(domain=[y_mid - half * VIEW_ASPECT, y_mid + half * VIEW_ASPECT])),
        x2="x2:Q",
        y2="y2:Q",
        color=alt.Color(
            MAGNITUDE.translate(ESCAPE),
            type="quantitative",
            title=MAGNITUDE,
            scale=alt.Scale(
                domain=[lo + p * (hi - lo) for p, _ in SEQ_MARKS], range=[c for _, c in SEQ_MARKS], interpolate="rgb"
            ),
            legend=alt.Legend(titleFontSize=10, labelFontSize=10, padding=8),
        ),
        strokeWidth=alt.StrokeWidth(
            MAGNITUDE.translate(ESCAPE), type="quantitative", scale=alt.Scale(range=[1.4, 3.2]), legend=None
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
