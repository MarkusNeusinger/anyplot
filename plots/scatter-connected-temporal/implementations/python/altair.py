""" anyplot.ai
scatter-connected-temporal: Connected Scatter Plot with Temporal Path
Library: altair 6.3.0 | Python 3.14.10
Quality: 86/100 | Updated: 2026-12-03
"""

import importlib
import os
import sys


# This file is named altair.py — remove the script directory from sys.path so
# importlib.import_module('altair') resolves the installed package, not this file.
_path0 = sys.path.pop(0)
alt = importlib.import_module("altair")
sys.path.insert(0, _path0)
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint continuous marks ramp (single-polarity), as (position, hex) stops
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Columns: set these to your table's column names
YEAR = "Year"  # role: time
UNEMPLOYMENT = "Unemployment rate (%)"  # role: x
INFLATION = "Inflation rate (%)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("phillips.csv")
# Unemployment vs. inflation over 30 years (Phillips curve), with a recession spike in the middle
rng = np.random.default_rng(18)
n_years = 30
unemployment = np.zeros(n_years)
inflation = np.zeros(n_years)
unemployment[0], inflation[0] = 6.1, 2.6
for i in range(1, n_years):
    unemployment[i] = unemployment[i - 1] + 0.25 * (5.0 - unemployment[i - 1]) + rng.normal(0, 0.45)
    inflation[i] = inflation[i - 1] + 0.25 * (2.2 - inflation[i - 1]) + rng.normal(0, 0.5)
unemployment[14:17] += [1.5, 3.0, 2.5]
inflation[14:17] -= [0.6, 1.2, 0.4]
df = pd.DataFrame(
    {YEAR: np.arange(1994, 1994 + n_years), UNEMPLOYMENT: unemployment.round(1), INFLATION: inflation.round(1)}
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
year_f, x_f, y_f = YEAR.translate(ESCAPE), UNEMPLOYMENT.translate(ESCAPE), INFLATION.translate(ESCAPE)


def span(col, pad=0.08):
    lo, hi = df[col].min(), df[col].max()
    return [float(lo - pad * (hi - lo)), float(hi + pad * (hi - lo))]


x_enc = alt.X(x_f, type="quantitative", title=UNEMPLOYMENT, scale=alt.Scale(domain=span(UNEMPLOYMENT), nice=False))
y_enc = alt.Y(y_f, type="quantitative", title=INFLATION, scale=alt.Scale(domain=span(INFLATION), nice=False))

# Row position along the path: the drawing order of the line
df["order"] = np.arange(len(df))

# Direction of time: the Imprint marks ramp, placed by its stop positions over the year range
year_lo, year_hi = df[YEAR].min(), df[YEAR].max()
year_scale = alt.Scale(
    domain=[float(year_lo + p * (year_hi - year_lo)) for p, _ in SEQ_MARKS],
    range=[c for _, c in SEQ_MARKS],
    interpolate="rgb",
)

path = (
    alt.Chart(df)
    .mark_line(strokeWidth=2.5, opacity=0.6, color=INK_SOFT)
    .encode(x=x_enc, y=y_enc, order=alt.Order("order:Q"))
)

points = (
    alt.Chart(df)
    .mark_point(filled=True, size=170, opacity=1, stroke=PAGE_BG, strokeWidth=1.5)
    .encode(
        x=x_enc,
        y=y_enc,
        color=alt.Color(
            year_f,
            type="quantitative",
            title=YEAR,
            scale=year_scale,
            legend=alt.Legend(format="d", gradientLength=160, gradientThickness=10),
        ),
        tooltip=[
            alt.Tooltip(year_f, type="quantitative", title=YEAR, format="d"),
            alt.Tooltip(x_f, type="quantitative", title=UNEMPLOYMENT, format=".1f"),
            alt.Tooltip(y_f, type="quantitative", title=INFLATION, format=".1f"),
        ],
    )
)

# Labels on key time points chosen by rule: start, end, peak unemployment, peak inflation
key_rows = {
    "start": df.index[0],
    "end": df.index[-1],
    "peak_u": df[UNEMPLOYMENT].idxmax(),
    "peak_i": df[INFLATION].idxmax(),
}
labels = df.loc[sorted(set(key_rows.values()))].copy()
# Labels sit above a marker in the upper half of the plot and below it in the lower half
above = labels[INFLATION] > df[INFLATION].median()


def year_text(rows, dy, dx=0, align="center"):
    return (
        alt.Chart(rows)
        .mark_text(fontSize=12, fontWeight="bold", color=INK, dy=dy, dx=dx, align=align)
        .encode(x=x_enc, y=y_enc, text=alt.Text(year_f, type="quantitative", format="d"))
    )


# The start label sits to the right of its marker, clear of the path that leaves it
is_start = labels.index == key_rows["start"]
year_labels = (
    year_text(labels[above & ~is_start], -16)
    + year_text(labels[~above & ~is_start], 18)
    + year_text(labels[is_start], 0, dx=16, align="left")
)

# Style
chart = (
    (path + points + year_labels)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            "scatter-connected-temporal · python · altair · anyplot.ai",
            fontSize=16,
            color=INK,
            subtitle="Unemployment vs. inflation: the path of the Phillips curve, year by year",
            subtitleFontSize=11,
            subtitleColor=INK_SOFT,
            subtitlePadding=4,
        ),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_axis(
        labelFontSize=11,
        labelColor=INK_SOFT,
        titleFontSize=13,
        titleColor=INK,
        titlePadding=8,
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        grid=True,
        gridOpacity=0.15,
        gridColor=INK,
    )
    .configure_title(color=INK)
    .configure_legend(
        orient="right",
        padding=10,
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=11,
        titleFontSize=11,
    )
    .interactive()
)

# Save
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
