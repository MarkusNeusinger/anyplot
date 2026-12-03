"""anyplot.ai
histogram-overlapping: Overlapping Histograms
Library: altair 6.2.2 | Python 3.13.15
Quality: pending | Updated: 2026-08-18
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette (position 1 is ALWAYS #009E73 — see default-style-guide.md)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

RESPONSE_TIME = "Response Time (ms)"  # role: values
DEPARTMENT = "Department"  # role: group

# Data: replace this block with your own table, for example df = pd.read_csv("response_times.csv")
np.random.seed(42)
df = pd.DataFrame(
    {
        RESPONSE_TIME: np.concatenate(
            [
                np.random.normal(loc=350, scale=80, size=150),
                np.random.normal(loc=420, scale=100, size=150),
                np.random.normal(loc=280, scale=60, size=150),
            ]
        ),
        DEPARTMENT: ["Engineering"] * 150 + ["Sales"] * 150 + ["Support"] * 150,
    }
)

# Plot
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
groups = list(df[DEPARTMENT].unique())
color_scale = alt.Scale(domain=groups, range=IMPRINT_PALETTE)

# Legend-bound selection — click a swatch to isolate that group's bars/rule
# (empty selection == everything selected, so the static PNG shows the un-highlighted state)
legend_highlight = alt.selection_point(fields=[DEPARTMENT], bind="legend", empty=True)

# One shared x encoding keeps bin edges aligned across groups. Fill stays semi-transparent so
# overlaps blend; each bar's own-color stroke traces its boundary through the blended region.
histograms = (
    alt.Chart(df)
    .mark_bar(binSpacing=0, cornerRadiusTopLeft=2, cornerRadiusTopRight=2, strokeWidth=1.1)
    .encode(
        x=alt.X(
            RESPONSE_TIME.translate(ESCAPE),
            type="quantitative",
            bin=alt.Bin(maxbins=24),
            title=RESPONSE_TIME,
            axis=alt.Axis(labelFontSize=12, titleFontSize=14, grid=False),
        ),
        y=alt.Y(
            "count()",
            type="quantitative",
            title="Frequency",
            stack=None,
            axis=alt.Axis(labelFontSize=12, titleFontSize=14, gridColor=INK, gridOpacity=0.15),
        ),
        color=alt.Color(
            DEPARTMENT.translate(ESCAPE),
            type="nominal",
            scale=color_scale,
            legend=alt.Legend(
                title=DEPARTMENT,
                titleFontSize=12,
                labelFontSize=12,
                orient="top-right",
                symbolSize=140,
                symbolStrokeWidth=0,
            ),
        ),
        stroke=alt.Stroke(DEPARTMENT.translate(ESCAPE), type="nominal", scale=color_scale, legend=None),
        fillOpacity=alt.condition(legend_highlight, alt.value(0.55), alt.value(0.08)),
        tooltip=[
            alt.Tooltip(DEPARTMENT.translate(ESCAPE), type="nominal", title=DEPARTMENT),
            alt.Tooltip("count()", title="Count"),
        ],
    )
    .add_params(legend_highlight)
)

# Dashed mean rule per group
mean_rules = (
    alt.Chart(df)
    .mark_rule(strokeDash=[6, 4], strokeWidth=2.5)
    .encode(
        x=alt.X(f"mean({RESPONSE_TIME.translate(ESCAPE)})", type="quantitative"),
        color=alt.Color(DEPARTMENT.translate(ESCAPE), type="nominal", scale=color_scale, legend=None),
        opacity=alt.condition(legend_highlight, alt.value(0.9), alt.value(0.08)),
    )
)

title = "histogram-overlapping · python · altair · anyplot.ai"
chart = (
    alt.layer(histograms, mean_rules)
    .properties(
        width=800,
        height=450,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title(title, fontSize=16, anchor="middle", color=INK),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(domainColor=INK_SOFT, tickColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK)
    .configure_legend(
        fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK, padding=8, cornerRadius=4
    )
)

# Save — PNG on the canonical 3200×1800 canvas (see prompts/library/altair.md "Canvas")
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
