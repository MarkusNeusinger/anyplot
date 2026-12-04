"""anyplot.ai
bar-diverging-likert: Likert Scale Diverging Bar Chart
Library: altair 6.1.0 | Python 3.13.13
Quality: pending | Updated: 2026-06-01
"""

import os

import altair as alt
import pandas as pd
from PIL import Image


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: diverging marks ramp (red pole, grey midpoint, blue pole) for the ordered Likert levels
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
DIV_MARKS_RANGE = ["#AE3030", "#6B6A63" if THEME == "light" else "#686762", "#4467A3"]
LABEL_INK = "#FAF8F1"  # on every ramp step: light ink keeps at least 4.5:1 on all five fills in both themes

# Constants
LABEL_MIN = 10  # segments narrower than this share get no in-bar label


def mix(a, b, t):
    """Blend hex color a into hex color b in sRGB; t=0 gives a, t=1 gives b."""
    return "#" + "".join(f"{round(int(a[i : i + 2], 16) * (1 - t) + int(b[i : i + 2], 16) * t):02X}" for i in (1, 3, 5))


# Columns: set these to your table's column names
QUESTION = "Survey question"  # role: question
STRONGLY_DISAGREE = "Strongly Disagree"  # role: strongly_disagree
DISAGREE = "Disagree"  # role: disagree
NEUTRAL = "Neutral"  # role: neutral
AGREE = "Agree"  # role: agree
STRONGLY_AGREE = "Strongly Agree"  # role: strongly_agree
RESPONSE = "Response"  # role: extra
SHARE = "Share of responses (%)"  # role: extra

LEVELS = [STRONGLY_DISAGREE, DISAGREE, NEUTRAL, AGREE, STRONGLY_AGREE]  # ordered scale, low to high

# Data: replace this block with your own table, one row per question and one column per Likert level
df = pd.DataFrame(
    {
        QUESTION: [
            "I feel valued at work",
            "My manager supports my growth",
            "I have the tools I need",
            "Work-life balance is respected",
            "Communication is transparent",
            "I see career advancement opportunities",
            "The company culture is inclusive",
            "My compensation is fair",
            "I would recommend this workplace",
            "I feel motivated daily",
        ],
        STRONGLY_DISAGREE: [3, 5, 2, 8, 12, 15, 4, 18, 6, 10],
        DISAGREE: [7, 10, 5, 15, 18, 22, 8, 25, 10, 16],
        NEUTRAL: [12, 15, 10, 14, 20, 18, 12, 15, 14, 18],
        AGREE: [45, 38, 48, 35, 30, 28, 42, 28, 40, 32],
        STRONGLY_AGREE: [33, 32, 35, 28, 20, 17, 34, 14, 30, 24],
    }
)

# Plot: reads only df and the constants above
mid = len(LEVELS) // 2
level_colors = [
    mix(DIV_MARKS_RANGE[0], DIV_MARKS_RANGE[1], 2 * k / (len(LEVELS) - 1))
    if k <= (len(LEVELS) - 1) / 2
    else mix(DIV_MARKS_RANGE[1], DIV_MARKS_RANGE[2], 2 * k / (len(LEVELS) - 1) - 1)
    for k in range(len(LEVELS))
]

# Sort by net agreement (agreeing levels minus disagreeing levels), lowest first
shares = df.set_index(QUESTION)[LEVELS]
net = shares[LEVELS[mid + 1 :]].sum(axis=1) - shares[LEVELS[:mid]].sum(axis=1)
shares = shares.loc[net.sort_values().index]
question_order = shares.index.tolist()

# Diverging layout: the middle level is split evenly across zero
ends = shares.cumsum(axis=1).sub(shares[LEVELS[:mid]].sum(axis=1) + shares[LEVELS[mid]] / 2, axis=0)
starts = ends - shares
segments = pd.DataFrame(
    {
        "start": starts.rename_axis(columns=RESPONSE).stack(),
        "end": ends.rename_axis(columns=RESPONSE).stack(),
        SHARE: shares.rename_axis(columns=RESPONSE).stack(),
    }
).reset_index()
segments["mid"] = (segments["start"] + segments["end"]) / 2
segments["label"] = segments[SHARE].map(lambda v: f"{v:.0f}%")
labeled = segments[segments[SHARE] >= LABEL_MIN]

ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
q = QUESTION.translate(ESCAPE)
r = RESPONSE.translate(ESCAPE)
s = SHARE.translate(ESCAPE)
y_axis = alt.Y(
    q,
    type="nominal",
    title=None,
    sort=question_order,
    scale=alt.Scale(paddingInner=0.3),
    axis=alt.Axis(labelFontSize=11, labelLimit=280),
)

# Zero rule sits beneath the bars, so it shows in the row gaps and never strikes through a label
zero_rule = alt.Chart(pd.DataFrame({"zero": [0]})).mark_rule(color=INK, strokeWidth=2).encode(x="zero:Q")

bars = (
    alt.Chart(segments)
    .mark_bar(stroke=PAGE_BG, strokeWidth=1.5)
    .encode(
        x=alt.X(
            "start:Q",
            title=SHARE,
            scale=alt.Scale(domain=[segments["start"].min() - 2, segments["end"].max() + 2], nice=False),
            axis=alt.Axis(titleFontSize=12, labelFontSize=11, labelExpr="abs(datum.value)"),
        ),
        x2="end:Q",
        y=y_axis,
        color=alt.Color(
            r,
            type="nominal",
            title=None,
            sort=None,
            scale=alt.Scale(domain=LEVELS, range=level_colors),
            legend=alt.Legend(
                labelFontSize=11, symbolSize=200, orient="bottom", direction="horizontal", padding=8, offset=8
            ),
        ),
        tooltip=[
            alt.Tooltip(q, type="nominal", title=QUESTION),
            alt.Tooltip(r, type="nominal", title=RESPONSE),
            alt.Tooltip(s, type="quantitative", title=SHARE, format=".0f"),
        ],
    )
)

labels = (
    alt.Chart(labeled)
    .mark_text(fontSize=12, fontWeight="bold", color=LABEL_INK)
    .encode(x="mid:Q", y=alt.Y(q, type="nominal", sort=question_order), text="label:N")
)

# Style
title_str = "bar-diverging-likert · python · altair · anyplot.ai"
chart = (
    alt.layer(zero_rule, bars, labels)
    .properties(
        width=800,
        height=450,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title(title_str, fontSize=16, anchor="middle", color=INK),
    )
    .configure_view(strokeWidth=0, fill=PAGE_BG)
    .configure_axisX(
        gridOpacity=0.15, gridColor=INK, domainColor=INK_SOFT, tickColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK
    )
    .configure_axisY(grid=False, domainColor=INK_SOFT, tickColor=INK_SOFT, labelColor=INK_SOFT)
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK)
)

# Save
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
