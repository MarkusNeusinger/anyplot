"""anyplot.ai
line-growth-percentile: Pediatric Growth Chart with Percentile Curves
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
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
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: position 1 for the patient, position 3 (blue, boys by clinical convention) for the bands
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
PATIENT_COLOR = IMPRINT_PALETTE[0]
BAND_COLOR = IMPRINT_PALETTE[2]

# Constants
FONT = "Helvetica Neue, Arial, sans-serif"
BAND_OPACITY = [0.36, 0.22, 0.14, 0.22, 0.36]  # darker near the extremes, lighter near the median
Z_SCORES = [-1.88, -1.28, -0.67, 0.0, 0.67, 1.28, 1.88]  # standard-normal z of P3 ... P97
CALLOUT_GAP = 1.2  # kg above the right end of the top curve where the callout text sits

# Columns: set these to your table's column names
AGE = "Age (months)"  # role: age_months
MEASUREMENT = "Weight (kg)"  # role: measurement
PERCENTILES = ["P3", "P10", "P25", "P50", "P75", "P90", "P97"]  # role: percentile_
PATIENT_AGE = "Patient age (months)"  # role: patient_age
PATIENT_VALUE = "Patient weight (kg)"  # role: patient_value

# Data: WHO-style weight-for-age reference for boys, one row per month, plus one patient's well-child visits.
# Replace this block with your own table, for example df = pd.read_csv("growth.csv")
age = np.arange(0, 37)
median = 3.3 + 4.08 * (1 - np.exp(-0.3146 * age)) + 0.1948 * age  # kg, steep early growth then near-linear
spread = 0.1144 + 0.0299 * np.exp(-0.975 * age)  # log-scale spread: P97 sits further above P50 than P3 below
visits = {0: 3.5, 1: 4.6, 2: 5.7, 4: 7.2, 6: 8.3, 9: 9.5, 12: 10.4, 15: 11.2, 18: 12.0, 24: 13.1, 30: 14.3, 36: 15.6}

df = pd.DataFrame({AGE: age})
for name, z in zip(PERCENTILES, Z_SCORES, strict=True):
    df[name] = median * np.exp(z * spread)
df[PATIENT_AGE] = df[AGE].where(df[AGE].isin(visits))
df[PATIENT_VALUE] = df[AGE].map(visits)

# Plot
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
age_max = df[AGE].max()
mid = PERCENTILES[len(PERCENTILES) // 2]
y_low = min(df[PERCENTILES[0]].min(), df[PATIENT_VALUE].min()) - 0.5
y_high = float(np.ceil(max(df[PERCENTILES[-1]].max(), df[PATIENT_VALUE].max()) + CALLOUT_GAP + 0.3))
y_ticks = np.arange(np.ceil(y_low / 2) * 2, y_high + 1, 2).tolist()

x_scale = alt.Scale(domain=[df[AGE].min(), age_max * 1.14], nice=False)
x_axis = alt.Axis(values=np.arange(df[AGE].min(), age_max + 1, 6).tolist(), grid=False)
x_enc = alt.X(AGE.translate(ESCAPE), type="quantitative", title=AGE, scale=x_scale, axis=x_axis)


def y_enc(field):
    return alt.Y(
        field.translate(ESCAPE),
        type="quantitative",
        title=MEASUREMENT,
        scale=alt.Scale(domain=[y_low, y_high]),
        axis=alt.Axis(values=y_ticks, grid=False),
    )


# Horizontal grid drawn as rules that stop at the last age, so none runs through the P3 ... P97 labels
grid_df = pd.DataFrame({"x_start": df[AGE].min(), "x_end": age_max, "y": y_ticks})
grid = (
    alt.Chart(grid_df)
    .mark_rule(color=INK, opacity=0.15, strokeWidth=1)
    .encode(
        x=alt.X("x_start:Q", title=AGE, scale=x_scale, axis=x_axis),
        x2="x_end:Q",
        y=alt.Y("y:Q", title=MEASUREMENT, scale=alt.Scale(domain=[y_low, y_high]), axis=alt.Axis(values=y_ticks)),
    )
)


# Graduated bands between adjacent percentile curves (P25-P75 is one band around the median)
band_edges = [(0, 1), (1, 2), (2, 4), (4, 5), (5, 6)]
band_layers = [
    alt.Chart(df)
    .mark_area(opacity=opacity, color=BAND_COLOR)
    .encode(x=x_enc, y=y_enc(PERCENTILES[lo]), y2=alt.Y2(PERCENTILES[hi].translate(ESCAPE)))
    for (lo, hi), opacity in zip(band_edges, BAND_OPACITY, strict=True)
]

# Percentile curves via transform_fold; the median is drawn thicker
lines = alt.Chart(df).transform_fold(fold=PERCENTILES, as_=["percentile", MEASUREMENT])
other_lines = (
    lines.transform_filter(alt.datum.percentile != mid)
    .mark_line(strokeWidth=0.8, opacity=0.55)
    .encode(x=x_enc, y=y_enc(MEASUREMENT), detail="percentile:N", color=alt.value(BAND_COLOR))
)
median_line = (
    lines.transform_filter(alt.datum.percentile == mid)
    .mark_line(strokeWidth=2.5)
    .encode(x=x_enc, y=y_enc(MEASUREMENT), color=alt.value(BAND_COLOR))
)

# Right-margin labels, each at the end of its own curve
label_df = pd.DataFrame({AGE: age_max, MEASUREMENT: [df[p].iloc[-1] for p in PERCENTILES], "label": PERCENTILES})
percentile_text = (
    alt.Chart(label_df)
    .mark_text(align="left", baseline="middle", dx=8, fontSize=11, fontWeight="bold", font=FONT)
    .encode(x=x_enc, y=y_enc(MEASUREMENT), text="label:N", color=alt.value(INK_SOFT))
)

# Patient trajectory with hover (Altair selection)
visited = alt.FieldValidPredicate(PATIENT_VALUE.translate(ESCAPE), valid=True)
nearest = alt.selection_point(nearest=True, on="pointerover", fields=[PATIENT_AGE], empty=False)
patient_x = alt.X(PATIENT_AGE.translate(ESCAPE), type="quantitative", title=AGE)
patient_y = alt.Y(PATIENT_VALUE.translate(ESCAPE), type="quantitative", title=MEASUREMENT)

patient_line = (
    alt.Chart(df)
    .transform_filter(visited)
    .mark_line(strokeWidth=2.5, interpolate="monotone")
    .encode(x=patient_x, y=patient_y, color=alt.value(PATIENT_COLOR))
)
patient_points = (
    alt.Chart(df)
    .transform_filter(visited)
    .mark_circle(stroke=PAGE_BG, strokeWidth=1.5)
    .encode(
        x=patient_x,
        y=patient_y,
        color=alt.value(PATIENT_COLOR),
        size=alt.condition(nearest, alt.value(160), alt.value(80)),
        tooltip=[
            alt.Tooltip(PATIENT_AGE.translate(ESCAPE), type="quantitative", title=AGE),
            alt.Tooltip(PATIENT_VALUE.translate(ESCAPE), type="quantitative", title=MEASUREMENT, format=".1f"),
        ],
    )
    .add_params(nearest)
)

# Callout at the latest visit: the percentile curve nearest to the patient's last weight
last = df.dropna(subset=[PATIENT_VALUE]).iloc[-1]
closest = (df.loc[df[AGE] == last[AGE], PERCENTILES] - last[PATIENT_VALUE]).abs().idxmin(axis=1).iloc[0]
callout_df = pd.DataFrame({PATIENT_AGE: [last[PATIENT_AGE]], PATIENT_VALUE: [last[PATIENT_VALUE]]})
callout_df["label"] = f"Patient A · ≈ {closest}"
callout_df["text_y"] = df[PERCENTILES[-1]].iloc[-1] + CALLOUT_GAP  # above the right end of the top curve
callout = (
    alt.Chart(callout_df)
    .mark_text(align="right", baseline="bottom", dy=-3, fontSize=11, fontWeight="bold", font=FONT)
    .encode(x=patient_x, y=alt.Y("text_y:Q", title=MEASUREMENT), text="label:N", color=alt.value(PATIENT_COLOR))
)
leader = (
    alt.Chart(callout_df)
    .mark_rule(strokeWidth=1)
    .encode(x=patient_x, y=alt.Y("text_y:Q", title=MEASUREMENT), y2=alt.Y2(PATIENT_VALUE.translate(ESCAPE)))
    .encode(color=alt.value(PATIENT_COLOR))
)

chart = (
    alt.layer(
        grid, *band_layers, other_lines, median_line, percentile_text, leader, patient_line, patient_points, callout
    )
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            "line-growth-percentile · python · altair · anyplot.ai",
            fontSize=16,
            color=INK,
            font=FONT,
            subtitle=f"Boys weight-for-age ({df[AGE].min()}–{age_max} months) · WHO-style reference percentiles",
            subtitleFontSize=11,
            subtitleColor=INK_MUTED,
            subtitleFont=FONT,
            anchor="start",
            offset=8,
        ),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_axis(
        labelFontSize=10,
        titleFontSize=12,
        titleColor=INK,
        labelColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.15,
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        titlePadding=8,
        labelFont=FONT,
        titleFont=FONT,
    )
)

# Save PNG (fit puts the whole chart on 3200 x 1800) and interactive HTML
chart.save(f"plot-{THEME}.png", scale_factor=4.0)

TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")
