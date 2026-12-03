""" anyplot.ai
bar-spine: Spine Plot for Two-Variable Proportions
Library: altair 6.3.0 | Python 3.14.10
Quality: 88/100 | Updated: 2026-12-03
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

# Imprint diverging marks ramp (ordered comfort scale): brand green pole, grey midpoint, matte red pole
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
DIV_MARKS_RANGE = [IMPRINT_PALETTE[0], "#6B6A63" if THEME == "light" else "#686762", IMPRINT_PALETTE[4]]
INK_LIGHT, INK_DARK = "#FFFFFF", "#1A1A17"

# Constants
MIN_LABEL_SHARE = 0.10  # segments thinner than this share of the bar stay unlabeled
NEUTRAL_LEVEL = "Neutral"  # the fill level that sits on the grey midpoint of the ramp

# Columns: set these to your table's column names
X_CATEGORY = "Age group"  # role: x_category
FILL_CATEGORY = "Technology comfort"  # role: fill_category
COUNT = "Respondents"  # role: count

# Data: replace this block with your own table, for example df = pd.read_csv("survey.csv")
age_groups = ["18-24", "25-34", "35-44", "45-54", "55-64", "65+"]
comfort_levels = ["Very comfortable", "Comfortable", "Neutral", "Uncomfortable"]
counts = [
    [280, 180, 60, 30],
    [420, 310, 90, 40],
    [380, 320, 120, 60],
    [200, 290, 180, 110],
    [120, 240, 200, 160],
    [60, 150, 170, 200],
]
df = pd.DataFrame(
    {
        X_CATEGORY: [age for age in age_groups for _ in comfort_levels],
        FILL_CATEGORY: comfort_levels * len(age_groups),
        COUNT: [n for row in counts for n in row],
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
X_FIELD = X_CATEGORY.translate(ESCAPE)
FILL_FIELD = FILL_CATEGORY.translate(ESCAPE)

table = df.pivot_table(index=X_CATEGORY, columns=FILL_CATEGORY, values=COUNT, aggfunc="sum", sort=False)
levels = list(table.columns)

# Ordered fill levels take steps of the diverging ramp, the neutral level on its midpoint
n_levels = len(levels)
mid = levels.index(NEUTRAL_LEVEL) if NEUTRAL_LEVEL in levels else None
if mid is None:
    ramp_pos = np.linspace(0, 1, n_levels)
else:
    below = 0.5 * np.arange(mid) / mid
    above = 0.5 + 0.5 * np.arange(n_levels - mid) / max(n_levels - 1 - mid, 1)
    ramp_pos = np.concatenate([below, above])
stops = np.array([[int(c[i : i + 2], 16) for i in (1, 3, 5)] for c in DIV_MARKS_RANGE])
level_colors = [
    "#" + "".join(f"{round(np.interp(p, [0, 0.5, 1], stops[:, k])):02X}" for k in range(3)) for p in ramp_pos
]


def luminance(hex_color):
    rgb = [int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


# Label ink with the higher contrast ratio against its own fill
label_ink_on = [
    INK_LIGHT if 1.05 / (luminance(c) + 0.05) >= (luminance(c) + 0.05) / (luminance(INK_DARK) + 0.05) else INK_DARK
    for c in level_colors
]

totals = table.sum(axis=1)
widths = totals / totals.sum()
bar_ends = widths.cumsum()
bar_starts = bar_ends - widths
bar_mids = (bar_starts + bar_ends) / 2
shares = table.div(totals, axis=0)
seg_ends = shares.cumsum(axis=1)
seg_starts = seg_ends - shares

spine = pd.DataFrame(
    [
        {
            X_CATEGORY: group,
            FILL_CATEGORY: level,
            "x_start": bar_starts[group],
            "x_end": bar_ends[group],
            "x_mid": bar_mids[group],
            "y_start": seg_starts.loc[group, level],
            "y_end": seg_ends.loc[group, level],
            "y_mid": (seg_starts.loc[group, level] + seg_ends.loc[group, level]) / 2,
            "share": shares.loc[group, level],
            "label": f"{shares.loc[group, level]:.0%}" if shares.loc[group, level] >= MIN_LABEL_SHARE else "",
            "label_ink": label_ink_on[j],
            COUNT: table.loc[group, level],
        }
        for group in table.index
        for j, level in enumerate(table.columns)
    ]
)

# One tick per bar at its midpoint, labeled with the bar's own category
tick_values = [round(float(m), 6) for m in bar_mids]
label_expr = " : ".join(
    [f"abs(datum.value - {m}) < 0.0005 ? '{group}'" for group, m in zip(table.index, tick_values, strict=True)] + ["''"]
)

bars = (
    alt.Chart(spine)
    .mark_rect(stroke=PAGE_BG, strokeWidth=0.5)
    .encode(
        x=alt.X(
            "x_start",
            type="quantitative",
            scale=alt.Scale(domain=[0, 1], nice=False),
            axis=alt.Axis(values=tick_values, labelExpr=label_expr, labelAngle=0, title=X_CATEGORY, grid=False),
        ),
        x2="x_end",
        y=alt.Y(
            "y_start",
            type="quantitative",
            scale=alt.Scale(domain=[0, 1], nice=False),
            axis=alt.Axis(format="%", title=f"Proportion within each {X_CATEGORY.lower()}"),
        ),
        y2="y_end",
        color=alt.Color(
            FILL_FIELD,
            type="nominal",
            title=FILL_CATEGORY,
            sort=None,
            scale=alt.Scale(domain=levels, range=level_colors),
        ),
        tooltip=[
            alt.Tooltip(X_FIELD, title=X_CATEGORY),
            alt.Tooltip(FILL_FIELD, title=FILL_CATEGORY),
            alt.Tooltip("share", type="quantitative", title="Proportion", format=".1%"),
            alt.Tooltip(COUNT, type="quantitative", title=COUNT),
        ],
    )
)

pct_labels = (
    alt.Chart(spine[spine["label"] != ""])
    .mark_text(align="center", baseline="middle", fontSize=12, fontWeight="bold")
    .encode(
        x=alt.X("x_mid", type="quantitative", scale=alt.Scale(domain=[0, 1], nice=False)),
        y=alt.Y("y_mid", type="quantitative", scale=alt.Scale(domain=[0, 1], nice=False)),
        text="label",
        color=alt.Color("label_ink", type="nominal", scale=None, legend=None),
    )
)

chart = (
    alt.layer(bars, pct_labels)
    .resolve_scale(color="independent")
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            "Technology Comfort by Age Group · bar-spine · python · altair · anyplot.ai",
            subtitle="Comfort with technology collapses sharply past age 55",
            fontSize=16,
            subtitleFontSize=12,
            anchor="start",
            offset=10,
        ),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        labelFontSize=12,
        titleFontSize=14,
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.15,
        labelColor=INK_SOFT,
        titleColor=INK,
    )
    .configure_title(color=INK, subtitleColor=INK_SOFT)
    .configure_legend(
        labelFontSize=12,
        titleFontSize=12,
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        orient="right",
        padding=8,
    )
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")

# Fit-to-canvas: a single layered chart lands on 3200 x 1800 already; pad, never crop
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
