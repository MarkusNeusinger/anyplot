"""anyplot.ai
bar-heart-rate-zones: Time in Heart Rate Zones Bar Chart
Library: altair 6.2.1 | Python 3.13.13
Quality: pending | Created: 2026-06-14
"""

import os

import altair as alt
import pandas as pd
from PIL import Image


# Theme tokens (Imprint palette, theme-adaptive chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Zone colors (Imprint palette) — semantic exception: conventional HR zone ramp, grey to red.
# Z1 grey → Imprint muted anchor, Z2 blue, Z3 brand green, Z4 ochre, Z5 matte red.
ZONE_COLORS = ["#6B6A63" if THEME == "light" else "#A8A79F", "#4467A3", "#009E73", "#BD8233", "#AE3030"]

# Constants
CANVAS_W, CANVAS_H = 3200, 1800
SCALE_FACTOR = 4.0

# Columns
ZONE = "Zone"  # role: zone
MINUTES = "Time (minutes)"  # role: minutes
ZONE_NAME = "Zone name"  # role: extra
HR_RANGE = "Heart rate range"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("zones.csv")
# 90-minute base endurance ride (mostly Z2 aerobic base building)
df = pd.DataFrame(
    {
        ZONE: ["Z1", "Z2", "Z3", "Z4", "Z5"],
        ZONE_NAME: ["Recovery", "Endurance", "Aerobic", "Threshold", "Maximum"],
        MINUTES: [12, 48, 18, 8, 4],
        HR_RANGE: ["50–59% max HR", "60–69% max HR", "70–79% max HR", "80–89% max HR", "90–100% max HR"],
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
SHARE = "Share of session"
LABEL = "Duration label"
SHARE_LABEL = "Share label"

zones = df[ZONE].tolist()
total = df[MINUTES].sum()
low_share = df[MINUTES].iloc[:2].sum() / total * 100
labelled = df.copy()
labelled[LABEL] = df[MINUTES].map(lambda m: f"{m:g} min")
labelled[SHARE_LABEL] = (df[MINUTES] / total * 100).map(lambda s: f"{s:.0f}%")

title = "bar-heart-rate-zones · python · altair · anyplot.ai"
subtitle = f"{total:g}-min base endurance ride · {low_share:.0f}% in low-intensity zones (Z1+Z2)"

x_zone = alt.X(
    ZONE.translate(ESCAPE),
    type="ordinal",
    sort=zones,
    title="Heart Rate Zone",
    axis=alt.Axis(labelPadding=6, labelAngle=0),
)
y_minutes = alt.Y(
    MINUTES.translate(ESCAPE),
    type="quantitative",
    title=MINUTES,
    scale=alt.Scale(domain=[0, df[MINUTES].max() * 1.2]),
    axis=alt.Axis(titlePadding=8),
)

# Bars — color encoding drives the legend (zone name → mapped color)
bars = (
    alt.Chart(labelled)
    .mark_bar(width={"band": 0.6})
    .encode(
        x=x_zone,
        y=y_minutes,
        color=alt.Color(
            ZONE_NAME.translate(ESCAPE),
            type="nominal",
            title=ZONE,
            sort=None,
            scale=alt.Scale(domain=df[ZONE_NAME].tolist(), range=ZONE_COLORS),
            legend=alt.Legend(symbolSize=90, symbolStrokeWidth=0),
        ),
        tooltip=[
            alt.Tooltip(ZONE.translate(ESCAPE), type="nominal", title=ZONE),
            alt.Tooltip(ZONE_NAME.translate(ESCAPE), type="nominal", title=ZONE_NAME),
            alt.Tooltip(MINUTES.translate(ESCAPE), type="quantitative", title=MINUTES),
            alt.Tooltip(HR_RANGE.translate(ESCAPE), type="nominal", title=HR_RANGE),
        ],
    )
)

# Duration labels above each bar
duration_labels = (
    alt.Chart(labelled)
    .mark_text(align="center", baseline="bottom", dy=-4, fontSize=11, fontWeight="bold")
    .encode(x=x_zone, y=y_minutes, text=alt.Text(LABEL, type="nominal"), color=alt.value(INK))
)

# Share-of-session labels above the duration labels
share_labels = (
    alt.Chart(labelled)
    .mark_text(align="center", baseline="bottom", dy=-18, fontSize=9, fontStyle="italic")
    .encode(x=x_zone, y=y_minutes, text=alt.Text(SHARE_LABEL, type="nominal"), color=alt.value(INK_SOFT))
)

chart = (
    alt.layer(bars, duration_labels, share_labels)
    .properties(
        width=CANVAS_W // 4,
        height=CANVAS_H // 4,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.TitleParams(
            text=title,
            fontSize=16,
            color=INK,
            anchor="start",
            offset=10,
            subtitle=subtitle,
            subtitleColor=INK_SOFT,
            subtitleFontSize=11,
        ),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.12,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=12,
    )
    .configure_axisX(grid=False)
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=10,
        padding=8,
        cornerRadius=4,
    )
)

# Save PNG, then fit to the exact canvas (never crop)
chart.save(f"plot-{THEME}.png", scale_factor=SCALE_FACTOR)
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (CANVAS_W, CANVAS_H):
    _scale = min(1.0, CANVAS_W / _img.width, CANVAS_H / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (CANVAS_W, CANVAS_H), PAGE_BG)
    _canvas.paste(_img, ((CANVAS_W - _img.width) // 2, (CANVAS_H - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

# Save interactive HTML
chart.save(f"plot-{THEME}.html")
