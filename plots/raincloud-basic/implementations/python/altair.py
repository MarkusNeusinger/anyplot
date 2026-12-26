"""anyplot.ai
raincloud-basic: Basic Raincloud Plot
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-26
"""

import os
import sys


# Avoid shadowing the installed altair package with this file's directory
sys.path[:] = [p for p in sys.path if os.path.realpath(p or ".") != os.path.dirname(os.path.realpath(__file__))]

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

# Imprint palette (positions 1-8)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
ROW_SPACING = 2.1  # distance between category baselines on the y scale
CLOUD_SCALE = 2.4  # density-to-height factor for the half violin
CLOUD_LIFT = 0.2  # the cloud starts above the box so the box hides no dip
BOX_HALF = 0.15  # half height of the box, in y units
JITTER = (-0.7, -0.3)  # rain falls below the box, with a visible gap

# Columns
SHIFT = "Shift pattern"  # role: category
SLEEP = "Average sleep per day (hours)"  # role: value

# Data: average sleep (hours) of 425 adults by shift pattern, listed top to bottom
rng = np.random.default_rng(50)
df = pd.DataFrame(
    {
        SHIFT: ["Day"] * 160 + ["Evening"] * 90 + ["Night"] * 120 + ["Rotating"] * 55,
        SLEEP: np.clip(
            np.concatenate(
                [
                    rng.normal(7.0, 0.9, 160),
                    rng.normal(8.4, 0.75, 90),
                    np.concatenate([rng.normal(5.2, 0.45, 60), rng.normal(7.7, 0.5, 60)]),
                    rng.normal(6.8, 1.5, 55),
                ]
            ),
            3.5,
            10.5,
        ),
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
COND, VAL = SHIFT.translate(ESCAPE), SLEEP.translate(ESCAPE)

conditions = list(dict.fromkeys(df[SHIFT]))
palette = [IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i in range(len(conditions))]
baseline = {c: (len(conditions) - 1 - i) * ROW_SPACING for i, c in enumerate(conditions)}
df["baseline"] = df[SHIFT].map(baseline)
df["rain_y"] = df["baseline"] + np.random.default_rng(7).uniform(JITTER[0], JITTER[1], len(df))
df["cloud_lo"] = df.groupby(SHIFT)[SLEEP].transform("min")
df["cloud_hi"] = df.groupby(SHIFT)[SLEEP].transform("max")

stats = (
    df.groupby(SHIFT, sort=False)[SLEEP]
    .agg(q1=lambda s: s.quantile(0.25), median="median", q3=lambda s: s.quantile(0.75))
    .reset_index()
)
fence = stats.set_index(SHIFT)
reach = 1.5 * (fence["q3"] - fence["q1"])
within = df[(df[SLEEP] >= df[SHIFT].map(fence["q1"] - reach)) & (df[SLEEP] <= df[SHIFT].map(fence["q3"] + reach))]
ends = within.groupby(SHIFT)[SLEEP].agg(lower_w="min", upper_w="max")
stats = stats.join(ends, on=SHIFT)
stats["baseline"] = stats[SHIFT].map(baseline)
stats["box_lo"] = stats["baseline"] - BOX_HALF
stats["box_hi"] = stats["baseline"] + BOX_HALF

# Axis range leaves half an hour around the data; clouds end at their group's own extremes
x_domain = [float(np.floor(df[SLEEP].min() * 2) / 2 - 0.5), float(np.ceil(df[SLEEP].max() * 2) / 2 + 0.5)]
y_domain = [JITTER[0] - 0.25, max(baseline.values()) + 1.6]

x_scale = alt.Scale(domain=x_domain)
y_scale = alt.Scale(domain=y_domain)
color = alt.Color(COND, type="nominal", scale=alt.Scale(domain=conditions, range=palette), legend=None)
x_enc = alt.X(VAL, type="quantitative", title=SLEEP, scale=x_scale, axis=alt.Axis(tickMinStep=1))

# Category labels sit on the baselines
label_expr = " : ".join(f"datum.value === {v} ? '{c}'" for c, v in baseline.items()) + " : ''"
y_axis = alt.Axis(
    values=list(baseline.values()),
    labelExpr=label_expr,
    title=None,
    labelFontSize=12,
    labelFontWeight="bold",
    labelColor=INK,
    labelPadding=8,
    domain=False,
    ticks=False,
    grid=False,
)

# Cloud: half violin rising above each box, cut at the group's lowest and highest value
cloud = (
    alt.Chart(df)
    .transform_density(
        VAL, as_=[VAL, "density"], groupby=[COND, "baseline", "cloud_lo", "cloud_hi"], extent=x_domain, steps=200
    )
    .transform_filter(f"datum['{SLEEP}'] >= datum.cloud_lo && datum['{SLEEP}'] <= datum.cloud_hi")
    .transform_calculate(
        floor=f"datum.baseline + {CLOUD_LIFT}", top=f"datum.baseline + {CLOUD_LIFT} + datum.density * {CLOUD_SCALE}"
    )
    .mark_area(orient="vertical", opacity=0.55, interpolate="monotone")
    .encode(
        x=x_enc,
        y=alt.Y("floor:Q", axis=y_axis, scale=y_scale),
        y2="top:Q",
        color=color,
        tooltip=[
            alt.Tooltip(COND, type="nominal", title=SHIFT),
            alt.Tooltip(VAL, type="quantitative", title=SLEEP, format=".1f"),
        ],
    )
)

# Box: quartiles, median and whiskers with end caps, all in ink
y_base = alt.Y("baseline:Q", scale=y_scale)
whiskers = (
    alt.Chart(stats)
    .mark_rule(strokeWidth=1.5, color=INK, opacity=1)
    .encode(x=alt.X("lower_w:Q", scale=x_scale), x2="upper_w:Q", y=y_base)
)
caps = (
    alt.Chart(stats)
    .transform_fold(["lower_w", "upper_w"], as_=["end", "cap_x"])
    .mark_tick(thickness=1.5, color=INK, opacity=1, orient="vertical", size=12)
    .encode(x=alt.X("cap_x:Q", scale=x_scale), y=y_base)
)
box = (
    alt.Chart(stats)
    .mark_bar(stroke=INK, strokeWidth=1.5, cornerRadius=2, fill=ELEVATED_BG, fillOpacity=0.95)
    .encode(x=alt.X("q1:Q", scale=x_scale), x2="q3:Q", y=alt.Y("box_lo:Q", scale=y_scale), y2="box_hi:Q")
)
median = (
    alt.Chart(stats)
    .mark_tick(thickness=3, color=INK, opacity=1, orient="vertical", size=12)
    .encode(x=alt.X("median:Q", scale=x_scale), y=y_base)
)

# Rain: small translucent jittered points below the box
rain = (
    alt.Chart(df)
    .mark_circle(size=28, opacity=0.5)
    .encode(
        x=x_enc,
        y=alt.Y("rain_y:Q", scale=y_scale),
        color=color,
        tooltip=[
            alt.Tooltip(COND, type="nominal", title=SHIFT),
            alt.Tooltip(VAL, type="quantitative", title=SLEEP, format=".1f"),
        ],
    )
)

chart = (
    alt.layer(cloud, whiskers, caps, box, median, rain)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title("raincloud-basic · python · altair · anyplot.ai", fontSize=16, anchor="middle", color=INK),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        labelFontSize=10,
        titleFontSize=12,
        titleFontWeight="bold",
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.15,
        labelColor=INK_SOFT,
        titleColor=INK,
    )
    .interactive()
)

# Save PNG, then fit to the canonical 3200×1800 canvas (no crop)
chart.save(f"plot-{THEME}.png", scale_factor=4.0)

TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

# Save HTML (interactive)
chart.save(f"plot-{THEME}.html")
