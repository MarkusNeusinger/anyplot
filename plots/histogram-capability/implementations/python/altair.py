"""anyplot.ai
histogram-capability: Process Capability Plot with Specification Limits
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-05
"""

import os
import sys


# Prevent self-import: this script is named altair.py; drop its directory from
# sys.path so `import altair` resolves to the installed package, not this file.
_here = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.realpath(p or ".") != os.path.realpath(_here)]

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image
from scipy import stats


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — semantic roles
BRAND = "#009E73"  # histogram bars (brand green)
COLOR_LIMIT = "#AE3030"  # LSL/USL lines (semantic: out-of-spec = bad/red)
COLOR_LIMIT_TEXT = "#AE3030" if THEME == "light" else "#E8837F"  # lighter red keeps 3:1 on the dark out-of-spec tint
COLOR_TARGET = "#4467A3"  # target / nominal line (blue)

# Constants
BIN_STEP = 0.004
PAD = 0.02  # axis margin beyond each limit, wide enough for the limit labels
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})

MEASUREMENT = "Shaft Diameter (mm)"  # role: measurement
LSL = "Lower spec limit (mm)"  # role: lsl
USL = "Upper spec limit (mm)"  # role: usl
TARGET = "Target (mm)"  # role: target

# Data
np.random.seed(42)
df = pd.DataFrame(
    {MEASUREMENT: np.random.normal(loc=10.002, scale=0.012, size=200), LSL: 9.95, USL: 10.05, TARGET: 10.00}
)

# Plot
measurements = df[MEASUREMENT]
lsl, usl, target = df[LSL].iloc[0], df[USL].iloc[0], df[TARGET].iloc[0]
mean_val = measurements.mean()
sigma = measurements.std(ddof=1)
cp = (usl - lsl) / (6 * sigma)
cpk = min((usl - mean_val) / (3 * sigma), (mean_val - lsl) / (3 * sigma))

x_lo, x_hi = lsl - PAD, usl + PAD
x_scale = alt.Scale(domain=[x_lo, x_hi], nice=False)
field = MEASUREMENT.translate(ESCAPE)

x_curve = np.linspace(x_lo, x_hi, 300)
y_curve = stats.norm.pdf(x_curve, mean_val, sigma) * len(df) * BIN_STEP
peak = max(np.histogram(measurements, bins=np.arange(x_lo, x_hi + BIN_STEP / 2, BIN_STEP))[0].max(), y_curve.max())
y_top = peak * 1.5
y_scale = alt.Scale(domain=[0, y_top], nice=False)
y_enc = alt.Y("y:Q", scale=y_scale, title="Frequency")

# Background zones (out-of-spec / in-spec)
zone_df = pd.DataFrame({"x": [x_lo, lsl, usl], "x2": [lsl, usl, x_hi], "zone": ["oos", "spec", "oos"]})
zones = (
    alt.Chart(zone_df)
    .mark_rect(opacity=0.12)
    .encode(
        x=alt.X("x:Q", scale=x_scale),
        x2="x2:Q",
        color=alt.Color("zone:N", scale=alt.Scale(domain=["oos", "spec"], range=[COLOR_LIMIT, BRAND]), legend=None),
    )
)

# Idiomatic histogram: mark_bar with the built-in bin transform on one fixed grid
hover = alt.selection_point(on="pointerover", empty=False)
histogram = (
    alt.Chart(df)
    .transform_bin("bin_lo", field, bin=alt.Bin(step=BIN_STEP, extent=[x_lo, x_hi], nice=False))
    # Rounding the edges merges bin keys that differ only by float error
    .transform_calculate(
        bin_start="round(datum.bin_lo * 1000) / 1000", bin_end="round(datum.bin_lo * 1000) / 1000 + %s" % BIN_STEP
    )
    .transform_aggregate(count="count()", groupby=["bin_start", "bin_end"])
    .mark_bar(stroke="white", strokeWidth=0.8, cornerRadiusTopLeft=2, cornerRadiusTopRight=2)
    .add_params(hover)
    .encode(
        x=alt.X("bin_start:Q", title=MEASUREMENT, scale=x_scale),
        x2="bin_end:Q",
        y2=alt.datum(0),
        y=alt.Y("count:Q", title="Frequency", scale=y_scale),
        color=alt.value(BRAND),
        opacity=alt.condition(hover, alt.value(1.0), alt.value(0.80)),
        tooltip=[
            alt.Tooltip("bin_start:Q", title="From (mm)", format=".3f"),
            alt.Tooltip("bin_end:Q", title="To (mm)", format=".3f"),
            alt.Tooltip("count:Q", title="Count"),
        ],
    )
)

# Fitted normal distribution curve
curve = (
    alt.Chart(pd.DataFrame({"x": x_curve, "y": y_curve}))
    .mark_line(color=INK, strokeWidth=2.5, opacity=0.85, interpolate="monotone")
    .encode(x=alt.X("x:Q", scale=x_scale), y=y_enc)
)

# Vertical rules: limits, target, mean
spec_rules = (
    alt.Chart(pd.DataFrame({"value": [lsl, usl]}))
    .mark_rule(color=COLOR_LIMIT, strokeWidth=2.5, strokeDash=[8, 4])
    .encode(x=alt.X("value:Q", scale=x_scale))
)
target_rule = (
    alt.Chart(pd.DataFrame({"value": [target]}))
    .mark_rule(color=COLOR_TARGET, strokeWidth=2.0, strokeDash=[4, 3])
    .encode(x=alt.X("value:Q", scale=x_scale))
)
mean_rule = (
    alt.Chart(pd.DataFrame({"value": [mean_val]}))
    .mark_rule(color=INK_MUTED, strokeWidth=1.5, strokeDash=[2, 2])
    .encode(x=alt.X("value:Q", scale=x_scale))
)

# Labels, each beside its rule and clear of the other rules
label_df = pd.DataFrame(
    {
        "x": [lsl, usl, target, mean_val],
        "y": [y_top * 0.94] * 4,
        "t": [f"LSL {lsl:.3f}", f"USL {usl:.3f}", f"Target {target:.3f}", f"x̄ = {mean_val:.3f}"],
        "align": ["right", "left", "right", "left"],
        "color": [COLOR_LIMIT_TEXT, COLOR_LIMIT_TEXT, COLOR_TARGET, INK_MUTED],
    }
)
label_encoding = {
    "x": alt.X("x:Q", scale=x_scale),
    "y": alt.Y("y:Q", scale=y_scale),
    "text": "t:N",
    "color": alt.Color("color:N", scale=None),
}
labels = alt.layer(
    *[
        alt.Chart(label_df[label_df["align"] == side])
        .mark_text(align=side, dx=dx, fontSize=12, fontWeight="bold", baseline="middle")
        .encode(**label_encoding)
        for side, dx in (("right", -6), ("left", 6))
    ]
)

# Capability indices and status, left-aligned inside the spec zone just right of the LSL rule
status = "CAPABLE" if cpk >= 1.33 else "NOT CAPABLE"
status_color = BRAND if cpk >= 1.33 else COLOR_LIMIT
cap_df = pd.DataFrame(
    {
        "x": [lsl + 0.002] * 2,
        "y": [y_top * 0.84, y_top * 0.76],
        "t": [f"Cp = {cp:.2f}   Cpk = {cpk:.2f}", status],
        "color": [INK, status_color],
    }
)
cap_text = (
    alt.Chart(cap_df)
    .mark_text(align="left", fontSize=13, fontWeight="bold", baseline="middle")
    .encode(
        x=alt.X("x:Q", scale=x_scale), y=alt.Y("y:Q", scale=y_scale), text="t:N", color=alt.Color("color:N", scale=None)
    )
)

# Compose
title_str = "histogram-capability · python · altair · anyplot.ai"
n_chars = len(title_str)
ratio = 67 / n_chars if n_chars > 67 else 1.0
title_fontsize = max(11, round(16 * ratio))

chart = (
    alt.layer(zones, histogram, curve, spec_rules, target_rule, mean_rule, labels, cap_text)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        padding=10,
        title=alt.Title(
            title_str,
            fontSize=title_fontsize,
            fontWeight="bold",
            anchor="start",
            color=INK,
            offset=12,
            subtitle=f"n={len(df)}   σ={sigma:.4f} mm   centered at {mean_val:.3f} mm",
            subtitleFontSize=12,
            subtitleColor=INK_SOFT,
        ),
    )
    .configure_axis(
        labelFontSize=10,
        titleFontSize=12,
        titleColor=INK,
        labelColor=INK_SOFT,
        grid=False,
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_title(color=INK)
    .configure_legend(disable=True)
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
