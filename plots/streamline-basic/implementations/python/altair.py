"""anyplot.ai
streamline-basic: Basic Streamline Plot
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-21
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

# Imprint palette: continuous speed uses the sequential ramp for marks (lines on the page)
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Disable data row limit
alt.data_transformers.disable_max_rows()

# Columns: set these to your table's column names
X_POS = "X position (m)"  # role: x
Y_POS = "Y position (m)"  # role: y
U_VEL = "Velocity u (m/s)"  # role: u
V_VEL = "Velocity v (m/s)"  # role: v
SPEED = "Flow speed (m/s)"  # role: extra
LINE_ID = "Streamline"  # role: extra
STEP = "Step"  # role: extra

# Data: replace this block with your own table, one row per streamline point, for example df = pd.read_csv("streamlines.csv")
# Vortex flow field (u = -y, v = x): its streamlines are closed circles, traced from the exact solution
radii = [0.4, 0.7, 1.0, 1.4, 1.8, 2.2, 2.6, 3.0]
n_points = 360  # points per orbit; the last point repeats the first, so every orbit closes exactly

rows = []
for line_id, r in enumerate(radii):
    phase = 0.1 * r
    for step, theta in enumerate(np.linspace(0, 2 * np.pi, n_points + 1)):
        px = r * np.cos(theta + phase)
        py = r * np.sin(theta + phase)
        # In this vortex the speed equals the distance from the center
        rows.append(
            {
                X_POS: px,
                Y_POS: py,
                U_VEL: -py,
                V_VEL: px,
                SPEED: round(float(np.hypot(px, py)), 6),
                LINE_ID: line_id,
                STEP: step,
            }
        )

df = pd.DataFrame(rows)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
title = "streamline-basic · python · altair · anyplot.ai"
lim = float(np.ceil(df[[X_POS, Y_POS]].abs().to_numpy().max() * 2 * 1.4) / 2)

# Three arrowheads per orbit, spread evenly and kept away from the start of the curve
arrows = df[df[STEP].isin([df[STEP].max() // 6, df[STEP].max() // 2, 5 * df[STEP].max() // 6])].copy()
arrows["Heading"] = np.degrees(np.arctan2(arrows[U_VEL], arrows[V_VEL]))  # clockwise from up, along the flow

lo, hi = df[SPEED].min(), df[SPEED].max()
speed_color = alt.Color(
    SPEED.translate(ESCAPE),
    type="quantitative",
    title=SPEED,
    scale=alt.Scale(
        domain=[lo + p * (hi - lo) for p, _ in SEQ_MARKS], range=[c for _, c in SEQ_MARKS], interpolate="rgb"
    ),
    legend=alt.Legend(
        titleFontSize=12,
        labelFontSize=11,
        type="gradient",
        orient="top-right",
        direction="vertical",
        symbolSize=120,
        rowPadding=2,
        offset=6,
    ),
)
speed_tip = alt.Tooltip(SPEED.translate(ESCAPE), type="quantitative", title=SPEED, format=".1f")
x_enc = alt.X(X_POS.translate(ESCAPE), type="quantitative", title=X_POS, scale=alt.Scale(domain=[-lim, lim]))
y_enc = alt.Y(Y_POS.translate(ESCAPE), type="quantitative", title=Y_POS, scale=alt.Scale(domain=[-lim, lim]))

lines = (
    alt.Chart(df)
    .mark_line(strokeWidth=3)
    .encode(
        x=x_enc,
        y=y_enc,
        color=speed_color,
        detail=alt.Detail(LINE_ID.translate(ESCAPE), type="nominal"),
        order=alt.Order(STEP.translate(ESCAPE), type="quantitative"),
        tooltip=speed_tip,
    )
)
heads = (
    alt.Chart(arrows)
    .mark_point(shape="triangle", filled=True, size=160, opacity=1, stroke=PAGE_BG, strokeWidth=1)
    .encode(
        x=x_enc,
        y=y_enc,
        color=speed_color.copy().legend(None),
        angle=alt.Angle("Heading", type="quantitative", scale=alt.Scale(domain=[0, 360], range=[0, 360]), legend=None),
        tooltip=speed_tip,
    )
)

chart = (
    alt.layer(lines, heads)
    .properties(
        width=570,  # with autosize "fit" the view is what remains inside this box; a 570x600 box leaves it square
        height=600,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        title=alt.Title(title, fontSize=18, anchor="middle"),
        background=PAGE_BG,
    )
    .configure_view(fill=PAGE_BG, stroke=INK_SOFT)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.10,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=12,
        titleFontSize=14,
        tickCount=8,
    )
    .configure_title(color=INK)
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK, padding=8)
)

# Save as PNG and HTML
chart.save(f"plot-{THEME}.png", scale_factor=4.0)

# Pad (never crop) up to the square target canvas
TARGET = (2400, 2400)
img = Image.open(f"plot-{THEME}.png").convert("RGB")
if img.width > TARGET[0] or img.height > TARGET[1]:
    raise SystemExit(f"altair produced {img.size}, exceeds target {TARGET}; shrink width/height")
canvas = Image.new("RGB", TARGET, PAGE_BG)
canvas.paste(img, ((TARGET[0] - img.width) // 2, (TARGET[1] - img.height) // 2))
canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")
