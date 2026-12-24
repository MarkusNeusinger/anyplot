""" anyplot.ai
dot-stacked: Stacked Dot Plot (Wilkinson Dot Plot) for Small Samples
Library: altair 6.3.0 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-24
"""

import os
import re

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: one hue per group, in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
DOT_NOUN = "rooftop solar system"  # what one row is, in the words of the example
REPEAT_SHARE = 0.5  # values repeat often when there are at most this many distinct values per row
GROUP_GAP = 1.6  # free space above the tallest stack of a group, in dot diameters

# Columns: set these to your table's column names
CAPACITY = "Installed capacity (kW)"  # role: value
DISTRICT = "District"  # role: group

# Data: replace this block with your own table, for example df = pd.read_csv("rooftop_pv.csv")
rng = np.random.default_rng(42)
older_homes = np.round(rng.lognormal(np.log(4.6), 0.30, 37) * 2) / 2
new_builds = np.round(rng.lognormal(np.log(7.2), 0.22, 29) * 2) / 2
df = pd.DataFrame(
    {
        CAPACITY: np.concatenate([older_homes, [14.5], new_builds]),
        DISTRICT: ["Millbrook, older homes"] * 38 + ["Larch Fields, new builds"] * 29,
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
dots = df.dropna(subset=[CAPACITY, DISTRICT]).copy()  # a dot needs a value and a baseline
groups = list(dots[DISTRICT].unique())
values = dots[CAPACITY].to_numpy(dtype=float)
distinct = np.unique(values)

# Coarse recording steps stack exactly over their value; fine values go into equal bins
binned = len(distinct) > REPEAT_SHARE * len(values)
if binned:
    raw_width = np.diff(np.histogram_bin_edges(values, bins="auto"))[0]
    magnitude = 10 ** np.floor(np.log10(raw_width))
    step = min((m * magnitude for m in (1, 2, 2.5, 5, 10) if m * magnitude >= raw_width), default=raw_width)
    dots["center"] = np.floor(dots[CAPACITY] / step) * step + step / 2  # a border value goes right
else:
    step = float(np.min(np.diff(distinct))) if len(distinct) > 1 else 1.0
    dots["center"] = dots[CAPACITY]

# Stack level of each dot, and one baseline per group from the bottom up (first group on top)
dots["level"] = dots.groupby([DISTRICT, "center"], sort=False).cumcount()
tallest = dots.groupby(DISTRICT, sort=False)["level"].max().reindex(groups) + 1
baselines = {}
level_top = 0.0
for name in reversed(groups):
    baselines[name] = level_top
    level_top += tallest[name] + GROUP_GAP
dots["y_dot"] = dots[DISTRICT].map(baselines) + dots["level"] + 0.5
total_levels = level_top - GROUP_GAP + 0.3

x_lo = dots["center"].min() - step
x_hi = dots["center"].max() + step

# One dot diameter in screen pixels: as wide as one step, narrower when the stacks would not fit
dot_px = alt.param(name="dot_px", expr=f"min({step} * width / {x_hi - x_lo}, height / {total_levels})")
x_scale = alt.Scale(domain=[x_lo, x_hi], nice=False, zero=False)
y_scale = alt.Scale(domain={"expr": "[0, height / dot_px]"}, nice=False, zero=False)
color_scale = alt.Scale(domain=groups, range=IMPRINT_PALETTE)

counts = dots.groupby(DISTRICT, sort=False).size()
labels = pd.DataFrame(
    {
        "label": [f"{name} (n = {counts[name]})" for name in groups],
        "x": x_lo,
        "x2": x_hi,
        "y_dot": [baselines[name] for name in groups],
        "group": groups,
    }
)

unit_match = re.search(r"\(([^)]*)\)", CAPACITY)
step_text = f"{step:g} {unit_match.group(1)}" if unit_match else f"{step:g}"
if binned:
    subtitle = f"One dot is one {DOT_NOUN} · Bin width: {step_text}, a value on a border goes to the right bin"
else:
    subtitle = f"One dot is one {DOT_NOUN} · Values recorded in steps of {step_text}, one stack per value"

dot_layer = (
    alt.Chart(dots)
    .mark_circle(
        size=alt.expr("pow(dot_px, 2)"),  # Vega sizes a circle by the area of its bounding square
        opacity=1,
        stroke=PAGE_BG,
        strokeWidth=alt.expr("dot_px * 0.05"),
    )
    .encode(
        x=alt.X(
            "center:Q",
            scale=x_scale,
            title=CAPACITY,
            axis=alt.Axis(tickCount=14, grid=False, domain=False, ticks=False, labelPadding=8),
        ),
        y=alt.Y("y_dot:Q", scale=y_scale, axis=None),
        color=alt.Color(DISTRICT.translate(ESCAPE), type="nominal", scale=color_scale, legend=None),
        tooltip=[
            alt.Tooltip(DISTRICT.translate(ESCAPE), title=DISTRICT),
            alt.Tooltip(CAPACITY.translate(ESCAPE), title=CAPACITY),
        ],
    )
)

baseline_layer = (
    alt.Chart(labels)
    .mark_rule(color=INK_SOFT, strokeWidth=1.2)
    .encode(x=alt.X("x:Q", scale=x_scale), x2="x2:Q", y=alt.Y("y_dot:Q", scale=y_scale, axis=None))
)

label_layer = (
    alt.Chart(labels)
    .mark_text(align="right", baseline="middle", dx=-12, fontSize=12, fontWeight="bold")
    .encode(
        x=alt.X("x:Q", scale=x_scale),
        y=alt.Y("y_dot:Q", scale=y_scale, axis=None),
        text="label:N",
        color=alt.Color("group:N", scale=color_scale, legend=None),
    )
)

chart = (
    alt.layer(baseline_layer, dot_layer, label_layer)
    .add_params(dot_px)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            "dot-stacked · python · altair · anyplot.ai",
            subtitle=subtitle,
            fontSize=16,
            subtitleFontSize=11,
            subtitleColor=INK_SOFT,
            subtitlePadding=6,
            anchor="start",
            offset=14,
        ),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(labelFontSize=10, titleFontSize=12, labelColor=INK_SOFT, titleColor=INK, titlePadding=10)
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
