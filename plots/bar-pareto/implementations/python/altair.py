""" anyplot.ai
bar-pareto: Pareto Chart with Cumulative Line
Library: altair 6.3.0 | Python 3.14.11
Quality: 90/100 | Updated: 2027-01-01
"""

import os

import altair as alt
import pandas as pd
from PIL import Image


# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: position 1 for the vital few, position 4 for the cumulative line
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
VITAL_COLOR = IMPRINT_PALETTE[0]
LINE_COLOR = IMPRINT_PALETTE[3]

# Constants
THRESHOLD = 80  # the 80/20 rule of a Pareto chart, in percent

# Columns: set these to your table's column names
CATEGORY = "Defect Type"  # role: category
COUNT = "Frequency"  # role: count
CUMULATIVE = "Cumulative Percentage (%)"  # role: extra
VITAL = "Vital few"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("defects.csv")
df = pd.DataFrame(
    {
        CATEGORY: [
            "Scratches",
            "Dents",
            "Misalignment",
            "Cracks",
            "Discoloration",
            "Burrs",
            "Warping",
            "Contamination",
            "Missing Parts",
            "Wrong Dimensions",
        ],
        COUNT: [187, 128, 95, 72, 54, 38, 27, 19, 12, 8],
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
table = df.sort_values(COUNT, ascending=False).reset_index(drop=True)
table[CUMULATIVE] = table[COUNT].cumsum() / table[COUNT].sum() * 100
table[VITAL] = table[CUMULATIVE].shift(1, fill_value=0) < THRESHOLD
sort_order = table[CATEGORY].tolist()
n_vital = int(table[VITAL].sum())
vital_share = table.loc[table[VITAL], CUMULATIVE].max()
subtitle_text = (
    f"Vital few (green): {n_vital} of {len(table)} categories account for {vital_share:.0f}% of all defect occurrences"
)

# Title with length-scaled fontsize (floor 11, default 16 at 67 chars)
title_text = "Manufacturing Defect Analysis · bar-pareto · python · altair · anyplot.ai"
n = len(title_text)
title_fs = max(11, round(16 * 67 / n)) if n > 67 else 16

x_axis = alt.X(CATEGORY.translate(ESCAPE), type="nominal", title=CATEGORY, sort=sort_order)
pct_scale = alt.Scale(domain=[0, 100])

# Bars: vital few → Imprint green, trivial many → theme-adaptive muted
bars = (
    alt.Chart(table)
    .mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
    .encode(
        x=x_axis.axis(labelAngle=-45, labelFontSize=10, titleFontSize=12),
        y=alt.Y(
            COUNT.translate(ESCAPE), type="quantitative", title=COUNT, axis=alt.Axis(labelFontSize=10, titleFontSize=12)
        ),
        color=alt.condition(f"datum['{VITAL}']", alt.value(VITAL_COLOR), alt.value(INK_MUTED)),
        tooltip=[
            alt.Tooltip(CATEGORY.translate(ESCAPE), type="nominal", title=CATEGORY),
            alt.Tooltip(COUNT.translate(ESCAPE), type="quantitative", title=COUNT),
            alt.Tooltip(CUMULATIVE.translate(ESCAPE), type="quantitative", title=CUMULATIVE, format=".1f"),
        ],
    )
)

# Cumulative % line on the secondary y-axis (Imprint ochre)
line = (
    alt.Chart(table)
    .mark_line(
        color=LINE_COLOR,
        strokeWidth=3,
        point=alt.OverlayMarkDef(color=LINE_COLOR, size=80, filled=True, stroke=PAGE_BG, strokeWidth=1.5),
    )
    .encode(
        x=x_axis,
        y=alt.Y(
            CUMULATIVE.translate(ESCAPE),
            type="quantitative",
            title=CUMULATIVE,
            scale=pct_scale,
            axis=alt.Axis(
                labelFontSize=10, titleFontSize=12, titleColor=LINE_COLOR, labelColor=LINE_COLOR, format=".0f"
            ),
        ),
        tooltip=[
            alt.Tooltip(CATEGORY.translate(ESCAPE), type="nominal", title=CATEGORY),
            alt.Tooltip(CUMULATIVE.translate(ESCAPE), type="quantitative", title=CUMULATIVE, format=".1f"),
        ],
    )
)

# Threshold reference line, labelled above the last (shortest) bar where the area is free
threshold_df = pd.DataFrame({"pct": [THRESHOLD], "label": [f"{THRESHOLD}%"], CATEGORY: [sort_order[-1]]})
rule = (
    alt.Chart(threshold_df)
    .mark_rule(strokeDash=[8, 6], strokeWidth=2, color=INK)
    .encode(y=alt.Y("pct:Q", scale=pct_scale))
)
rule_label = (
    alt.Chart(threshold_df)
    .mark_text(align="center", dy=-9, fontSize=11, fontWeight="bold", color=INK_SOFT)
    .encode(x=x_axis, y=alt.Y("pct:Q", scale=pct_scale), text="label:N")
)

# Compose: bars + cumulative line + reference line, independent y-scales
chart = (
    alt.layer(bars, line + rule + rule_label)
    .resolve_scale(y="independent")
    .properties(
        width=800,
        height=450,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title(
            text=title_text,
            subtitle=subtitle_text,
            fontSize=title_fs,
            subtitleFontSize=10,
            subtitleColor=INK_SOFT,
            color=INK,
        ),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_axis(domainColor=INK_SOFT, tickColor=INK_SOFT, grid=False, labelColor=INK_SOFT, titleColor=INK)
    .configure_axisY(grid=True, gridDash=[4, 4], gridColor=INK, gridOpacity=0.15)
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK)
)

# Save at 3200 × 1800
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")

TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
