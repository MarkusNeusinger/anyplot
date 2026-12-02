"""anyplot.ai
rose-basic: Basic Rose Chart
Library: altair 6.2.2 | Python 3.13.14
Quality: pending | Updated: 2026-07-25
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

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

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

# Plot
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
month_f, rain_f = MONTH.translate(ESCAPE), RAINFALL.translate(ESCAPE)

n = len(df)
values = df[RAINFALL].to_numpy(dtype=float)
step_angle = 2 * np.pi / n
mid_angles = (np.arange(n) + 0.5) * step_angle

# Radial scale: zero at the center, the outermost gridline at a quarter-step above the data,
# with headroom beyond it for the month labels. The radius range stays at Vega-Lite's default
# (the half of the fitted view), so the layers share one geometry.
ring_top = np.ceil(np.nanmax(values) / 4 / 5) * 5 * 4
ring_values = ring_top * np.arange(1, 5) / 4
LABEL_ROOM = 1.25
radius_scale = alt.Scale(type="linear", domain=[0, ring_top * LABEL_ROOM], zero=True)

# theta identity scale: without it, Altair auto-fits each layer's theta domain on its own,
# which rotates every layer by a different amount. 0 is 12 o'clock, increasing clockwise.
theta_scale = alt.Scale(domain=[0, 2 * np.pi], range=[0, 2 * np.pi])

# Gridline rings: mark_point / mark_line drop the radius channel in vl-convert, so each
# ring is a nearly full unfilled arc driven by data columns.
grid_data = pd.DataFrame({"value": ring_values, "start": 0.0, "end": 2 * np.pi - 0.001})
gridlines = (
    alt.Chart(grid_data)
    .mark_arc(filled=False, stroke=INK_SOFT, strokeWidth=1.0, strokeOpacity=0.35, strokeDash=[6, 4])
    .encode(
        theta=alt.Theta("start:Q", scale=theta_scale),
        theta2=alt.Theta2("end:Q"),
        radius=alt.Radius("value:Q", scale=radius_scale),
    )
)

# Gridline labels sit on the wedge boundary with the shortest neighbouring petals and are
# drawn above the wedges (the innermost ring on the second best boundary, clear of the
# smallest petal's value label), each over a halo in the page color so a petal tip never cuts it.
boundary_height = np.maximum(values, np.roll(values, 1))
best, second = np.argsort(boundary_height, kind="stable")[:2]
grid_label_data = pd.DataFrame(
    {
        "value": ring_values,
        "label": [f"{v:g} mm" for v in ring_values],
        "theta": np.where(np.arange(4) < 1, second, best) * step_angle,
    }
)
grid_label_enc = {
    "theta": alt.Theta("theta:Q", scale=theta_scale),
    "radius": alt.Radius("value:Q", scale=radius_scale),
    "text": "label:N",
}
grid_halo = (
    alt.Chart(grid_label_data)
    .mark_text(fontSize=10, dy=6, align="center", baseline="top", stroke=PAGE_BG, strokeWidth=5, color=PAGE_BG)
    .encode(**grid_label_enc)
)
grid_labels = (
    alt.Chart(grid_label_data)
    .mark_text(fontSize=10, dy=6, align="center", baseline="top", color=INK_SOFT)
    .encode(**grid_label_enc)
)

# Rose wedges: equal angles, radius proportional to the value, one color, a thin page-colored separator
wedge_data = df.assign(start=np.arange(n) * step_angle, end=(np.arange(n) + 1) * step_angle)
rose = (
    alt.Chart(wedge_data)
    .mark_arc(stroke=PAGE_BG, strokeWidth=2, innerRadius=0, fill=IMPRINT_PALETTE[0])
    .encode(
        theta=alt.Theta("start:Q", stack=None, scale=theta_scale),
        theta2=alt.Theta2("end:Q"),
        radius=alt.Radius(rain_f, type="quantitative", scale=radius_scale),
        tooltip=[
            alt.Tooltip(month_f, type="nominal", title=MONTH),
            alt.Tooltip(rain_f, type="quantitative", title=RAINFALL),
        ],
    )
)

# Value labels just beyond each wedge tip, a fixed offset in data units
label_data = df.assign(theta=mid_angles, label_radius=values + ring_top * 0.12)
value_labels = (
    alt.Chart(label_data)
    .mark_text(fontSize=11, fontWeight="bold")
    .encode(
        theta=alt.Theta("theta:Q", scale=theta_scale),
        radius=alt.Radius("label_radius:Q", scale=radius_scale),
        text=alt.Text(rain_f, type="quantitative"),
        color=alt.value(INK),
    )
)

# Category labels just outside the outermost gridline
month_data = df.assign(theta=mid_angles, label_radius=ring_top * 1.12)
month_labels = (
    alt.Chart(month_data)
    .mark_text(fontSize=14, fontWeight="bold")
    .encode(
        theta=alt.Theta("theta:Q", scale=theta_scale),
        radius=alt.Radius("label_radius:Q", scale=radius_scale),
        text=alt.Text(month_f, type="nominal"),
        color=alt.value(INK),
    )
)

chart = (
    alt.layer(gridlines, rose, grid_halo, grid_labels, value_labels, month_labels)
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

TW, TH = 2400, 2400
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")
