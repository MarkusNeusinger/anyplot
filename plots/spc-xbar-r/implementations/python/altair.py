""" anyplot.ai
spc-xbar-r: Statistical Process Control Chart (X-bar/R)
Library: altair 6.3.0 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-01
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
BRAND = IMPRINT_PALETTE[0]  # in-control data series
OOC_COLOR = IMPRINT_PALETTE[4]  # out-of-control signal (semantic red)
ZONE_COLOR = IMPRINT_PALETTE[2]  # sigma zone bands
WARN_COLOR = "#DDCC77"  # warning limits (semantic amber)

# Constants: Shewhart control chart factors for subgroups of n=5
A2, D3, D4 = 0.577, 0.0, 2.114

# Columns: set these to your table's column names
SAMPLE = "Sample number"  # role: sample_id
MEAN = "Sample mean X̄ (mm)"  # role: sample_mean
RANGE = "Sample range R (mm)"  # role: sample_range
UCL = "Upper control limit"  # role: ucl
LCL = "Lower control limit"  # role: lcl
CENTER = "Center line"  # role: center_line

# Data: replace this block with your own table, for example df = pd.read_csv("samples.csv")
np.random.seed(42)
measurements = np.random.normal(25.0, 0.05, (30, 5))  # CNC shaft diameters in mm, subgroups of 5
measurements[7] += 0.15
measurements[16] -= 0.18
measurements[23] += 0.20
df = pd.DataFrame(
    {
        SAMPLE: np.arange(1, len(measurements) + 1),
        MEAN: measurements.mean(axis=1),
        RANGE: measurements.max(axis=1) - measurements.min(axis=1),
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
x_domain = [df[SAMPLE].min() - 2.5, df[SAMPLE].max() + 2.5]
LEVEL, KIND, LABEL, LOW, HIGH, SHADE, OOC = "level", "kind", "label", "low", "high", "shade", "ooc"
ABOVE, LEFT, TEXT_COLOR = "above", "left", "text_color"
kind_scale = ["limit", "warn", "center"]

x_bar_bar = df[MEAN].mean()
r_bar = df[RANGE].mean()
panels = [
    # (value column, center, upper limit, lower limit, y-axis title, x-axis title)
    (MEAN, x_bar_bar, x_bar_bar + A2 * r_bar, x_bar_bar - A2 * r_bar, "X̄ (mm)", ""),
    (RANGE, r_bar, D4 * r_bar, D3 * r_bar, "Range R (mm)", SAMPLE),
]

charts = []
for value_col, center, ucl, lcl, y_title, x_title in panels:
    up_2s, up_1s = center + (2 / 3) * (ucl - center), center + (1 / 3) * (ucl - center)
    low_2s, low_1s = center - (2 / 3) * (center - lcl), center - (1 / 3) * (center - lcl)

    zones = pd.DataFrame({LOW: [low_2s, low_1s], HIGH: [up_2s, up_1s], SHADE: [0.07, 0.14]})
    lines = pd.DataFrame(
        {
            LEVEL: [ucl, up_2s, center, low_2s, lcl],
            KIND: ["limit", "warn", "center", "warn", "limit"],
            LABEL: ["UCL", "+2σ", "CL", "−2σ", "LCL"],
        }
    )
    lines[LEFT] = [True, True, False, True, True]  # limits and warnings left, centre line right
    lines[TEXT_COLOR] = [OOC_COLOR, INK_SOFT, INK, INK_SOFT, OOC_COLOR]
    # +2σ sits below its line, away from the UCL; an LCL on the zero floor keeps its label above
    lines[ABOVE] = [True, False, True, True, lcl <= 0]
    lines[SAMPLE] = [x_domain[0] if left else x_domain[1] for left in lines[LEFT]]
    panel = df.copy()
    panel[CENTER], panel[UCL], panel[LCL] = center, ucl, lcl
    panel[OOC] = (panel[value_col] > panel[UCL]) | (panel[value_col] < panel[LCL])

    x_enc = alt.X(
        SAMPLE.translate(ESCAPE),
        type="quantitative",
        title=x_title,
        scale=alt.Scale(domain=x_domain, nice=False),
        axis=alt.Axis(tickMinStep=1, grid=False),
    )
    y_enc = alt.Y(value_col.translate(ESCAPE), type="quantitative", title=y_title, scale=alt.Scale(zero=False))
    tooltip = [
        alt.Tooltip(SAMPLE.translate(ESCAPE), title=SAMPLE),
        alt.Tooltip(value_col.translate(ESCAPE), format=".4f"),
    ]

    bands = (
        alt.Chart(zones)
        .mark_rect(color=ZONE_COLOR)
        .encode(y=alt.Y(f"{LOW}:Q"), y2=f"{HIGH}:Q", opacity=alt.Opacity(f"{SHADE}:Q", scale=None, legend=None))
    )
    line = alt.Chart(panel).mark_line(color=BRAND, strokeWidth=2.5).encode(x=x_enc, y=y_enc)
    pts = (
        alt.Chart(panel[~panel[OOC]])
        .mark_point(color=BRAND, size=120, filled=True, stroke=PAGE_BG, strokeWidth=1)
        .encode(x=x_enc, y=y_enc, tooltip=tooltip)
    )
    signals = (
        alt.Chart(panel[panel[OOC]])
        .mark_point(color=OOC_COLOR, size=240, filled=True, opacity=1, stroke=PAGE_BG, strokeWidth=1.5, shape="diamond")
        .encode(x=x_enc, y=y_enc, tooltip=tooltip)
    )
    kind_color = alt.Color(
        f"{KIND}:N", scale=alt.Scale(domain=kind_scale, range=[OOC_COLOR, WARN_COLOR, INK]), legend=None
    )
    # label text keeps readable contrast: the amber lines carry INK_SOFT text
    label_color = alt.Color(f"{TEXT_COLOR}:N", scale=None)
    rules = (
        alt.Chart(lines)
        .mark_rule()
        .encode(
            y=f"{LEVEL}:Q",
            color=kind_color,
            strokeDash=alt.StrokeDash(
                f"{KIND}:N", scale=alt.Scale(domain=kind_scale, range=[[8, 4], [4, 4], [1, 0]]), legend=None
            ),
            strokeWidth=alt.StrokeWidth(
                f"{KIND}:N", scale=alt.Scale(domain=kind_scale, range=[2, 1.5, 2.5]), legend=None
            ),
        )
    )
    label_layers = [
        alt.Chart(lines[(lines[LEFT] == left) & (lines[ABOVE] == above)])
        .mark_text(
            align="left" if left else "right",
            dx=4 if left else -4,
            dy=-11 if above else 11,
            fontSize=12,
            fontWeight="bold",
        )
        .encode(x=f"{SAMPLE.translate(ESCAPE)}:Q", y=f"{LEVEL}:Q", text=f"{LABEL}:N", color=label_color)
        for left in (True, False)
        for above in (True, False)
    ]
    charts.append((bands + line + pts + signals + rules + alt.layer(*label_layers)).properties(width=720, height=165))

chart = (
    alt.vconcat(*charts, spacing=14)
    .properties(
        background=PAGE_BG,
        padding=10,
        title=alt.Title(
            "CNC Shaft Diameter Monitoring · spc-xbar-r · python · altair · anyplot.ai",
            fontSize=15,
            anchor="middle",
            offset=8,
            fontWeight="bold",
            color=INK,
        ),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.15,
        gridDash=[2, 4],
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=11,
        titleFontSize=13,
    )
)

# Save: a concat chart ignores autosize, so scale an overshoot down and centre it on the canvas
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
