"""anyplot.ai
heatmap-cohort-retention: Cohort Retention Heatmap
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
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette (amber is the warning anchor outside the categorical pool)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
ANYPLOT_AMBER = "#DDCC77"

# Imprint sequential ramp for fields (colored cells that fill the plot), low -> high
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
RETENTION_MAX = 100  # retention is a percentage: period 0 is always 100

# Columns: set these to your table's column names
COHORT = "Signup cohort"  # role: cohort
PERIOD = "Months since signup"  # role: period
RETENTION = "Retention (%)"  # role: retention_rate
COHORT_SIZE = "Cohort size"  # role: cohort_size

# Data: replace this block with your own table, for example df = pd.read_csv("retention.csv")
np.random.seed(42)
cohort_names = [f"{m} 2024" for m in ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct"]]
sizes = np.random.randint(800, 2500, size=len(cohort_names))

rows = []
for i, cohort in enumerate(cohort_names):
    for period in range(len(cohort_names) - i):
        if period == 0:
            retention = 100.0
        elif period == 1:
            retention = np.random.uniform(55, 72)
        else:
            retention = rows[-1][RETENTION] * np.random.uniform(0.85, 0.95)
            retention += np.random.uniform(-2, 2)
            retention = max(5, min(retention, 100))
        rows.append({COHORT: cohort, PERIOD: period, RETENTION: round(retention, 1), COHORT_SIZE: int(sizes[i])})
df = pd.DataFrame(rows)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
title = "heatmap-cohort-retention · python · altair · anyplot.ai"

# Y label carries the cohort size; cohorts keep the data's order (earliest first)
LABEL = "Cohort (users)"
df[LABEL] = [f"{c} (n={n:,})" for c, n in zip(df[COHORT], df[COHORT_SIZE], strict=True)]


# Cell text takes whichever of the two inks has more contrast against the cell's ramp color
def rel_luminance(rgb):
    lin = np.where(rgb / 255 <= 0.03928, rgb / 255 / 12.92, ((rgb / 255 + 0.055) / 1.055) ** 2.4)
    return float(lin @ [0.2126, 0.7152, 0.0722])


def text_ink(value):
    pos = [p for p, _ in SEQ_FIELDS]
    rgb = np.array(
        [np.interp(value / RETENTION_MAX, pos, [int(c[k : k + 2], 16) for _, c in SEQ_FIELDS]) for k in (1, 3, 5)]
    )
    lum = rel_luminance(rgb)
    on_light = (lum + 0.05) / (rel_luminance(np.array([26.0, 26.0, 23.0])) + 0.05)
    on_dark = (rel_luminance(np.array([240.0, 239.0, 232.0])) + 0.05) / (lum + 0.05)
    return "#1A1A17" if on_light > on_dark else "#F0EFE8"


df["ink"] = [text_ink(v) for v in df[RETENTION]]

# Average retention drop from signup to the next period, for the callout above the second column
first_period, second_period = np.sort(df[PERIOD].unique())[:2]
avg_drop = round(RETENTION_MAX - df.loc[df[PERIOD] == second_period, RETENTION].mean())
top_cohort = df.loc[df[PERIOD].idxmax(), LABEL]

x_enc = alt.X(
    PERIOD.translate(ESCAPE),
    type="ordinal",
    title=PERIOD,
    axis=alt.Axis(
        labelExpr="'Month ' + datum.value",
        labelAngle=-40,
        labelFontSize=12,
        titleFontSize=15,
        titleFontWeight="bold",
        domainWidth=0,
        tickWidth=0,
        titlePadding=10,
        labelPadding=6,
    ),
)
y_enc = alt.Y(
    LABEL.translate(ESCAPE),
    type="ordinal",
    title=COHORT,
    sort=None,
    axis=alt.Axis(
        labelFontSize=12,
        titleFontSize=15,
        titleFontWeight="bold",
        domainWidth=0,
        tickWidth=0,
        titlePadding=10,
        labelPadding=6,
    ),
)

heatmap = (
    alt.Chart(df)
    .mark_rect(stroke=PAGE_BG, strokeWidth=1.5, cornerRadius=2)
    .encode(
        x=x_enc,
        y=y_enc,
        color=alt.Color(
            RETENTION.translate(ESCAPE),
            type="quantitative",
            title=RETENTION,
            scale=alt.Scale(
                domain=[RETENTION_MAX * p for p, _ in SEQ_FIELDS], range=[c for _, c in SEQ_FIELDS], interpolate="rgb"
            ),
            legend=alt.Legend(
                titleFontSize=13, labelFontSize=12, gradientLength=240, gradientThickness=16, orient="right", offset=8
            ),
        ),
        tooltip=[
            alt.Tooltip(COHORT.translate(ESCAPE), type="nominal", title=COHORT),
            alt.Tooltip(PERIOD.translate(ESCAPE), type="ordinal", title=PERIOD),
            alt.Tooltip(COHORT_SIZE.translate(ESCAPE), type="quantitative", title=COHORT_SIZE, format=","),
            alt.Tooltip(RETENTION.translate(ESCAPE), type="quantitative", title=RETENTION, format=".1f"),
        ],
    )
)

# Retention value inside each cell, ink chosen per cell for contrast
values = (
    alt.Chart(df)
    .mark_text(fontSize=12, fontWeight="bold")
    .encode(
        x=x_enc,
        y=y_enc,
        text=alt.Text(RETENTION.translate(ESCAPE), type="quantitative", format=".0f"),
        color=alt.Color("ink:N", scale=None, legend=None),
    )
)

# Amber outline on the earliest cohort's row: the cohort with the most periods observed
highlight = (
    alt.Chart(df[df[LABEL] == top_cohort])
    .mark_rect(fill=None, stroke=ANYPLOT_AMBER, strokeWidth=2.5, cornerRadius=2)
    .encode(x=x_enc, y=y_enc)
)

# Callout above the second column: the average drop right after signup
cliff = (
    alt.Chart(df[(df[LABEL] == top_cohort) & (df[PERIOD] == second_period)].assign(note=f"avg −{avg_drop}%"))
    .mark_text(fontSize=12, fontWeight="bold", dy=-36, color=INK, clip=False)
    .encode(x=x_enc, y=y_enc, text="note:N")
)

chart = (
    alt.layer(heatmap, highlight, values, cliff)
    .resolve_scale(color="independent")
    .properties(
        width=600,
        height=600,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            title,
            fontSize=16,
            fontWeight="bold",
            anchor="middle",
            color=INK,
            subtitle="Monthly SaaS user retention — steepest loss in the first month, then a slow decline",
            subtitleFontSize=12,
            subtitleColor=INK_MUTED,
            subtitlePadding=22,
        ),
    )
    .configure_view(fill=PAGE_BG, stroke="transparent")
    .configure_axis(domainColor=INK_SOFT, tickColor=INK_SOFT, gridOpacity=0.0, labelColor=INK_SOFT, titleColor=INK)
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK, padding=8)
)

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
