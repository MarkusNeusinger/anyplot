""" anyplot.ai
bar-broken-axis: Broken-Axis Bar Chart for Values with an Extreme Outlier
Library: altair 6.3.0 | Python 3.14.11
Quality: 87/100 | Created: 2026-12-24
"""

import math
import os
import textwrap

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BRAND = "#009E73"  # Imprint palette position 1, the single bar colour

# Constants
GAP_SHARE = 0.11  # height of the visible gap, as a share of the drawn units
BAR_HALF = 0.32  # half the bar width, in category slots
SLASH_HALF = 0.4  # half the width of a bar's break slash, in category slots
AXIS_SLASH_HALF = 0.07  # half the width of the axis break slash
WRAP = 14  # characters per line of a category name

# Columns: set these to your table's column names
STATION = "Weather station"  # role: category
RAINFALL = "Rainfall in 24 hours (mm)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("rainfall.csv")
df = pd.DataFrame(
    {
        STATION: [
            "Harbor Point",
            "North Cape",
            "Gull Island",
            "Saltmarsh",
            "Kelp Bay",
            "Breakwater",
            "Lighthouse Hill",
            "Tidewater Flats",
        ],
        RAINFALL: [14, 6, 0, 19, 182, 23, 9, 11],
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
values = df[RAINFALL].astype(float).to_numpy()
present = np.sort(values[~np.isnan(values)])

# The skipped range comes from the widest gap between the sorted values
widest = int(np.argmax(np.diff(present)))
below_top, above_bottom = present[widest], present[widest + 1]
raw_step = max(below_top, 1e-9) / 5
magnitude = 10 ** math.floor(math.log10(raw_step))
step = next(m * magnitude for m in (1, 2, 5, 10) if m * magnitude >= raw_step)
decimals = max(0, -math.floor(math.log10(step)))
lower_limit = (math.ceil(below_top / step) + 1) * step
upper_limit = max((math.floor(above_bottom / step) - 2) * step, lower_limit + step)
top = (math.ceil(present[-1] / step) + 1) * step
gap = GAP_SHARE * (lower_limit + top - upper_limit)
shift = upper_limit - lower_limit - gap  # display = value - shift above the gap
gap_top = lower_limit + gap
y_max = top - shift
slash_rise = 0.35 * gap  # keeps each slash clear of the other piece

# Bar pieces in display units: the lower piece up to the gap, the upper piece above it
x = np.arange(len(df))
cut = values > upper_limit
pieces = pd.concat(
    [
        pd.DataFrame(
            {"x0": x - BAR_HALF, "x1": x + BAR_HALF, "y0": 0.0, "y1": np.minimum(values, lower_limit), "cut": cut}
        ),
        pd.DataFrame({"x0": x - BAR_HALF, "x1": x + BAR_HALF, "y0": gap_top, "y1": values - shift, "cut": cut}).loc[
            cut
        ],
    ]
)
pieces[STATION] = np.concatenate([df[STATION].to_numpy(), df[STATION].to_numpy()[cut]])
pieces[RAINFALL] = np.concatenate([values, values[cut]])
pieces = pieces.dropna(subset=["y1"])

labels = pd.DataFrame({"x": x, "y": np.where(cut, values - shift, values), "text": values}).dropna()
labels["text"] = labels["text"].map(lambda v: f"{v:,.{decimals}f}")

# Break marks: two parallel slashes on every cut bar and on the axis, all at the gap's height
slash_rows = []
for i in x[cut]:
    for level, name in ((lower_limit, "low"), (gap_top, "high")):
        slash_rows += [
            {"id": f"{i}-{name}", "x": i - SLASH_HALF, "y": level - slash_rise},
            {"id": f"{i}-{name}", "x": i + SLASH_HALF, "y": level + slash_rise},
        ]
x_min = -0.6
axis_rise = slash_rise * AXIS_SLASH_HALF / SLASH_HALF
for level, name in ((lower_limit, "low"), (gap_top, "high")):
    slash_rows += [
        {"id": f"axis-{name}", "x": x_min - AXIS_SLASH_HALF, "y": level - axis_rise},
        {"id": f"axis-{name}", "x": x_min + AXIS_SLASH_HALF, "y": level + axis_rise},
    ]
slashes = pd.DataFrame(slash_rows)
axis_line = pd.DataFrame({"x": [x_min, x_min], "y0": [0.0, gap_top], "y1": [lower_limit, y_max]})

# Ticks on both sides of the gap, none inside it
ticks = list(np.arange(0, lower_limit + step / 2, step)) + list(np.arange(upper_limit, top + step / 2, step) - shift)
tick_expr = (
    f"format(datum.value > {gap_top / 2 + lower_limit / 2} ? datum.value + {shift} : datum.value, ',.{decimals}f')"
)
names = [textwrap.fill(str(name), WRAP) for name in df[STATION]]
name_list = "[" + ", ".join(repr(name) for name in names) + "]"
name_expr = f"split({name_list}[datum.value], '\\n')"

x_scale = alt.Scale(domain=[x_min, len(df) - 0.4], nice=False, zero=False)
y_scale = alt.Scale(domain=[0, y_max], nice=False)
x_axis = alt.Axis(
    values=list(x),
    labelExpr=name_expr,
    grid=False,
    ticks=False,
    labelAngle=0,
    labelPadding=8,
    labelFontSize=11,
    labelColor=INK,
    titlePadding=10,
)
y_axis = alt.Axis(
    values=ticks, labelExpr=tick_expr, domain=False, tickCount=len(ticks), labelPadding=10, titlePadding=12
)

bars = (
    alt.Chart(pieces)
    .mark_rect(color=BRAND)
    .encode(
        x=alt.X("x0", type="quantitative", scale=x_scale, axis=x_axis, title=STATION),
        x2="x1",
        y=alt.Y("y0", type="quantitative", scale=y_scale, axis=y_axis, title=RAINFALL),
        y2="y1",
        tooltip=[
            alt.Tooltip(STATION.translate(ESCAPE), type="nominal", title=STATION),
            alt.Tooltip(RAINFALL.translate(ESCAPE), type="quantitative", title=RAINFALL),
        ],
    )
)

value_labels = (
    alt.Chart(labels)
    .mark_text(baseline="bottom", dy=-6, fontSize=12, fontWeight="bold", color=INK)
    .encode(
        x=alt.X("x", type="quantitative", scale=x_scale, axis=x_axis, title=STATION),
        y=alt.Y("y", type="quantitative", scale=y_scale, axis=y_axis, title=RAINFALL),
        text="text",
    )
)

axis_rule = (
    alt.Chart(axis_line)
    .mark_rule(color=INK_SOFT, strokeWidth=1)
    .encode(
        x=alt.X("x", type="quantitative", scale=x_scale, axis=x_axis, title=STATION),
        y=alt.Y("y0", type="quantitative", scale=y_scale, axis=y_axis, title=RAINFALL),
        y2="y1",
    )
)

break_marks = (
    alt.Chart(slashes)
    .mark_line(color=INK, strokeWidth=2.5, strokeCap="round", clip=False)
    .encode(
        x=alt.X("x", type="quantitative", scale=x_scale, axis=x_axis, title=STATION),
        y=alt.Y("y", type="quantitative", scale=y_scale, axis=y_axis, title=RAINFALL),
        detail="id",
    )
)

title = "Storm Rainfall at Coastal Stations · bar-broken-axis · python · altair · anyplot.ai"
title_size = max(11, round(16 * min(1.0, 67 / len(title))))
skip_text = f"Value axis skips {lower_limit:,.{decimals}f} to {upper_limit:,.{decimals}f}: cut bars are shorter than their value"

chart = (
    alt.layer(bars, axis_rule, break_marks, value_labels)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            title,
            subtitle=skip_text,
            fontSize=title_size,
            subtitleFontSize=11,
            subtitleColor=INK_SOFT,
            anchor="start",
            offset=12,
        ),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.15,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=12,
    )
    .configure_title(color=INK)
)

# Save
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
