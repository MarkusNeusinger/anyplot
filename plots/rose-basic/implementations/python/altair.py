""" anyplot.ai
rose-basic: Basic Rose Chart
Library: altair 6.3.0 | Python 3.14.10
Quality: 88/100 | Updated: 2026-12-04
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: continuous marks ramp (single polarity), per-theme stops
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
GRID_STEP = 25  # spacing of the radial gridlines, in data units
CHART_RADIUS = 220  # pixel radius of the outermost gridline

# Columns: set these to your table's column names
MONTH = "Month"  # role: category
RAINFALL = "Rainfall (mm)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("rainfall.csv")
df = pd.DataFrame(
    {
        MONTH: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
        RAINFALL: [78, 52, 68, 45, 35, 28, 22, 30, 55, 85, 92, 88],
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
MONTH_F, RAINFALL_F = MONTH.translate(ESCAPE), RAINFALL.translate(ESCAPE)

n = len(df)
angle_step = 2 * np.pi / n
grid_top = float(np.ceil(df[RAINFALL].max() / GRID_STEP) * GRID_STEP)
grid_values = np.arange(GRID_STEP, grid_top + GRID_STEP / 2, GRID_STEP)

wedges = df.assign(
    start=np.arange(n) * angle_step,
    end=(np.arange(n) + 1) * angle_step,
    mid=(np.arange(n) + 0.5) * angle_step,
    value_r=df[RAINFALL] + 0.14 * grid_top,
    month_r=1.15 * grid_top,
)

# One radius scale for every layer; theta is an identity scale (without it Altair fits each
# layer's theta domain on its own and the labels drift off their wedges): raw radians,
# 0 = 12 o'clock, clockwise.
RADIUS = alt.Scale(type="linear", domain=[0, grid_top], range=[0, CHART_RADIUS])
THETA = alt.Scale(domain=[0, 2 * np.pi], range=[0, 2 * np.pi])

# Radial gridlines: near-full unfilled arcs (mark_arc is the mark family that honors "radius"
# in vl-convert; a full 2*pi sweep trips its autosize bug)
rings = pd.DataFrame({"value": grid_values, "start": 0.0, "end": 2 * np.pi - 0.001})
gridlines = (
    alt.Chart(rings)
    .mark_arc(filled=False, stroke=INK_SOFT, strokeWidth=1.0, strokeOpacity=0.35, strokeDash=[6, 4])
    .encode(
        theta=alt.Theta("start:Q", scale=THETA), theta2=alt.Theta2("end:Q"), radius=alt.Radius("value:Q", scale=RADIUS)
    )
)

# Wedges, colored by value along the marks ramp placed by position in the data's range
lo, hi = df[RAINFALL].min(), df[RAINFALL].max()
rose = (
    alt.Chart(wedges)
    .mark_arc(stroke=PAGE_BG, strokeWidth=2, innerRadius=0)
    .encode(
        theta=alt.Theta("start:Q", stack=None, scale=THETA),
        theta2=alt.Theta2("end:Q"),
        radius=alt.Radius(f"{RAINFALL_F}:Q", scale=RADIUS),
        color=alt.Color(
            f"{RAINFALL_F}:Q",
            title=RAINFALL,
            legend=None,
            scale=alt.Scale(
                domain=[lo + p * (hi - lo) for p, _ in SEQ_MARKS], range=[c for _, c in SEQ_MARKS], interpolate="rgb"
            ),
        ),
        tooltip=[
            alt.Tooltip(MONTH_F, type="nominal", title=MONTH),
            alt.Tooltip(RAINFALL_F, type="quantitative", title=RAINFALL),
        ],
    )
)


# Text layers sit above the wedges; a page-colored copy underneath (the halo) keeps each label
# clear of rings and wedge edges without a stroke eating into the glyphs
def text_layer(data, theta, radius, text, size, weight, color, **mark):
    base = alt.Chart(data).encode(
        theta=alt.Theta(theta, type="quantitative", scale=THETA),
        radius=alt.Radius(radius, type="quantitative", scale=RADIUS),
        text=alt.Text(text),
    )
    halo = base.mark_text(fontSize=size, fontWeight=weight, stroke=PAGE_BG, strokeWidth=5, **mark).encode(
        color=alt.value(PAGE_BG)
    )
    fill = base.mark_text(fontSize=size, fontWeight=weight, **mark).encode(color=alt.value(color))
    return alt.layer(halo, fill)


# Ring labels at the start boundary of the shortest wedge, on its side of the boundary, just
# outside each ring, where no wedge reaches
ring_labels = rings.assign(
    label=[f"{v:g} mm" for v in rings["value"]], theta=df[RAINFALL].to_numpy().argmin() * angle_step
)
grid_labels = text_layer(
    ring_labels, "theta", "value", "label", 10, "normal", INK_SOFT, align="right", baseline="top", dx=-4, dy=3
)
value_labels = text_layer(wedges, "mid", "value_r", f"{RAINFALL_F}:Q", 11, "bold", INK)
month_labels = text_layer(wedges, "mid", "month_r", f"{MONTH_F}:N", 14, "bold", INK)

chart = (
    alt.layer(gridlines, rose, grid_labels, value_labels, month_labels)
    .properties(
        width=600,
        height=600,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title(
            text="rose-basic · python · altair · anyplot.ai", fontSize=16, anchor="middle", offset=14, color=INK
        ),
    )
    .configure_view(strokeWidth=0, fill=PAGE_BG)
    .configure_axis(grid=False, domain=False, ticks=False, labels=False, title=None)
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)

# Canvas hard rule: pad (never crop) up to the exact 2400x2400 target.
TW, TH = 2400, 2400
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")
