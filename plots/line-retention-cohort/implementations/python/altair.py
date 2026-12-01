"""anyplot.ai
line-retention-cohort: User Retention Curve by Cohort
Library: altair 6.2.1 | Python 3.13.14
Quality: pending | Updated: 2026-06-20
"""

import os
import sys


# Prevent this file from shadowing the installed altair package
_this_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p) != _this_dir]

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

# Imprint palette: all eight positions, one per cohort in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
TARGET = 20  # retention threshold (%) drawn as the dashed reference line
SHAPES = ["circle", "square", "cross", "diamond", "triangle-up", "triangle-down", "diamond", "square"]

# Columns: set these to your table's column names
WEEK = "Weeks Since Signup"  # role: time_period
RETENTION = "Retention (%)"  # role: retention_rate
COHORT = "Cohort"  # role: cohort
COHORT_SIZE = "Cohort size (users)"  # role: cohort_size

# Data: replace this block with your own table, for example df = pd.read_csv("retention.csv")
np.random.seed(42)
cohorts = {
    "Jan 2025": {"size": 1245, "half_life": 3.5},
    "Feb 2025": {"size": 1102, "half_life": 4.0},
    "Mar 2025": {"size": 1380, "half_life": 4.8},
    "Apr 2025": {"size": 1510, "half_life": 5.5},
    "May 2025": {"size": 1423, "half_life": 6.2},
}
weeks = np.arange(0, 13)
rows = []
for cohort_name, info in cohorts.items():
    retention = 100 * np.exp(-weeks / info["half_life"])
    noise = np.concatenate([[0], np.cumsum(np.random.randn(12) * 1.5)])
    retention = np.clip(retention + noise, 5, 100)
    retention[0] = 100.0
    for w, r in zip(weeks, retention, strict=True):
        rows.append({WEEK: w, RETENTION: round(r, 1), COHORT: cohort_name, COHORT_SIZE: info["size"]})
df = pd.DataFrame(rows)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
LABEL = "Cohort label"
ORDER = "Cohort rank"
df[LABEL] = [f"{c} (n={s:,})" for c, s in zip(df[COHORT], df[COHORT_SIZE], strict=True)]
labels = list(df[LABEL].unique())
n = len(labels)
df[ORDER] = df[LABEL].map({label: i for i, label in enumerate(labels)})
ranks = list(range(n))
opacity_range = list(np.linspace(0.60, 1.0, n))
width_range = list(np.linspace(1.8, 4.2, n))
size_range = list(np.linspace(60, 180, n))
week_domain = [df[WEEK].min(), df[WEEK].max()]

wk, ret, lab, rank = (c.translate(ESCAPE) for c in (WEEK, RETENTION, LABEL, ORDER))
tooltip = [
    alt.Tooltip(lab, type="nominal", title=COHORT),
    alt.Tooltip(wk, type="quantitative", title=WEEK),
    alt.Tooltip(ret, type="quantitative", title=RETENTION),
]

# Interactive hover highlight
highlight = alt.selection_point(fields=[LABEL], on="pointerover", empty=False)

# Reference line at the retention threshold, drawn first so the curves sit above it
threshold_df = pd.DataFrame({RETENTION: [TARGET]})
threshold = (
    alt.Chart(threshold_df)
    .mark_rule(strokeDash=[8, 6], strokeWidth=2, color=INK_MUTED)
    .encode(y=alt.Y(ret, type="quantitative"))
)
threshold_label = (
    alt.Chart(threshold_df)
    .mark_text(text=f"{TARGET}% Target", align="left", dx=5, dy=-12, fontSize=13, fontWeight="bold", color=INK_MUTED)
    .encode(x=alt.value(20), y=alt.Y(ret, type="quantitative"))
)

# Axis encodings
x_enc = alt.X(wk, type="quantitative", title=WEEK, scale=alt.Scale(domain=week_domain), axis=alt.Axis(tickMinStep=1))
y_enc = alt.Y(ret, type="quantitative", title=RETENTION, scale=alt.Scale(domain=[0, 100]), axis=alt.Axis(format=".0f"))
color_enc = alt.Color(
    lab,
    type="nominal",
    scale=alt.Scale(domain=labels, range=IMPRINT_PALETTE),
    sort=labels,
    legend=alt.Legend(title=COHORT, symbolStrokeWidth=3, symbolSize=150),
)

# Lines with graduated width and opacity: newer cohorts thicker and more opaque
lines = (
    alt.Chart(df)
    .mark_line()
    .encode(
        x=x_enc,
        y=y_enc,
        color=color_enc,
        strokeWidth=alt.condition(
            highlight,
            alt.value(6),
            alt.StrokeWidth(rank, type="ordinal", scale=alt.Scale(domain=ranks, range=width_range), legend=None),
        ),
        opacity=alt.condition(
            highlight,
            alt.value(1.0),
            alt.Opacity(rank, type="ordinal", scale=alt.Scale(domain=ranks, range=opacity_range), legend=None),
        ),
        detail=alt.Detail(lab, type="nominal"),
        tooltip=tooltip,
    )
    .add_params(highlight)
)

# Points with graduated size and a distinct shape per cohort for color-vision accessibility
points = (
    alt.Chart(df)
    .mark_point(filled=True)
    .encode(
        x=alt.X(wk, type="quantitative"),
        y=alt.Y(ret, type="quantitative"),
        color=alt.Color(lab, type="nominal", scale=alt.Scale(domain=labels, range=IMPRINT_PALETTE), legend=None),
        shape=alt.Shape(lab, type="nominal", scale=alt.Scale(domain=labels, range=SHAPES), legend=None),
        opacity=alt.condition(
            highlight,
            alt.value(1.0),
            alt.Opacity(rank, type="ordinal", scale=alt.Scale(domain=ranks, range=opacity_range), legend=None),
        ),
        size=alt.condition(
            highlight,
            alt.value(200),
            alt.Size(rank, type="ordinal", scale=alt.Scale(domain=ranks, range=size_range), legend=None),
        ),
        tooltip=tooltip,
    )
)

title_str = "line-retention-cohort · python · altair · anyplot.ai"
chart = (
    alt.layer(threshold, threshold_label, lines, points)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            title_str,
            fontSize=16,
            fontWeight="bold",
            color=INK,
            subtitle="Newer cohorts retain better — product improvements are working",
            subtitleFontSize=12,
            subtitleColor=INK_SOFT,
        ),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_axis(
        domain=False,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.15,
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
    )
    .configure_title(color=INK)
)

# Save: landscape canvas 3200 × 1800
TW, TH = 3200, 1800
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")
