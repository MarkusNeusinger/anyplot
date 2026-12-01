"""anyplot.ai
histogram-capability: Process Capability Plot with Specification Limits
Library: altair 6.2.1 | Python 3.13.14
Quality: pending | Updated: 2026-06-20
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

# Imprint palette: semantic roles
BRAND = "#009E73"  # histogram bars (brand green)
COLOR_LIMIT = "#AE3030"  # LSL/USL lines (semantic: out-of-spec = bad/red)
COLOR_TARGET = "#4467A3"  # target / nominal line (blue)

# Label text colors: lighter tints of the line colors on the dark page
TEXT_LIMIT = COLOR_LIMIT if THEME == "light" else "#E06666"
TEXT_TARGET = COLOR_TARGET if THEME == "light" else "#8FAEE0"

# Constants
CAPABLE_CPK = 1.33  # a process with Cpk at or above this counts as capable

# Columns: set these to your table's column names
MEASUREMENT = "Shaft Diameter (mm)"  # role: measurement
LSL = "LSL (mm)"  # role: lsl
USL = "USL (mm)"  # role: usl
TARGET = "Target (mm)"  # role: target

# Data: replace this block with your own table, for example df = pd.read_csv("measurements.csv")
np.random.seed(42)
df = pd.DataFrame(
    {MEASUREMENT: np.random.normal(loc=10.002, scale=0.012, size=200), LSL: 9.95, USL: 10.05, TARGET: 10.00}
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
M, L, U, T = (c.translate(ESCAPE) for c in (MEASUREMENT, LSL, USL, TARGET))

measurements = df[MEASUREMENT].dropna()
n_measurements = len(measurements)
lsl, usl, target = df[LSL].iloc[0], df[USL].iloc[0], df[TARGET].iloc[0]
mean_val = measurements.mean()
sigma = measurements.std(ddof=1)
cp = (usl - lsl) / (6 * sigma)
cpk = min((usl - mean_val) / (3 * sigma), (mean_val - lsl) / (3 * sigma))

# Axis spans both limits and the data, with a margin on each side
x_lo = min(lsl, measurements.min()) - 0.14 * (usl - lsl)
x_hi = max(usl, measurements.max()) + 0.14 * (usl - lsl)
x_scale = alt.Scale(domain=[x_lo, x_hi])
bin_step = (usl - lsl) / 25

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

# Idiomatic histogram: mark_bar with built-in bin transform
bins = alt.Bin(step=bin_step, extent=[x_lo, x_hi], nice=False)
hover = alt.selection_point(on="pointerover", empty=False)
histogram = (
    alt.Chart(df)
    .mark_bar(stroke="white", strokeWidth=0.8, cornerRadiusTopLeft=2, cornerRadiusTopRight=2)
    .add_params(hover)
    .encode(
        x=alt.X(M, type="quantitative", bin=bins, title=MEASUREMENT, scale=x_scale),
        y=alt.Y("count()", type="quantitative", title="Frequency"),
        color=alt.value(BRAND),
        opacity=alt.condition(hover, alt.value(1.0), alt.value(0.80)),
        tooltip=[alt.Tooltip(M, type="quantitative", bin=bins, title="Range"), alt.Tooltip("count()", title="Count")],
    )
)

# Fitted normal distribution curve, scaled to the bar counts
x_curve = np.linspace(x_lo, x_hi, 300)
y_curve = stats.norm.pdf(x_curve, mean_val, sigma) * n_measurements * bin_step
curve = (
    alt.Chart(pd.DataFrame({"x": x_curve, "y": y_curve}))
    .mark_line(color=INK, strokeWidth=2.5, opacity=0.85, interpolate="monotone")
    .encode(x=alt.X("x:Q", scale=x_scale), y="y:Q")
)

# Specification limit lines (LSL / USL), target and mean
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

# Limit and target labels (near top of plot area); the target label sits left of its
# rule so that neither the rule nor the mean line crosses the text
lsl_label = (
    alt.Chart(pd.DataFrame({"v": [lsl], "t": [f"LSL {lsl:.3f}"]}))
    .mark_text(align="right", dx=-6, fontSize=12, fontWeight="bold", color=TEXT_LIMIT)
    .encode(x=alt.X("v:Q", scale=x_scale), y=alt.value(12), text="t:N")
)
usl_label = (
    alt.Chart(pd.DataFrame({"v": [usl], "t": [f"USL {usl:.3f}"]}))
    .mark_text(align="left", dx=6, fontSize=12, fontWeight="bold", color=TEXT_LIMIT)
    .encode(x=alt.X("v:Q", scale=x_scale), y=alt.value(12), text="t:N")
)
target_label = (
    alt.Chart(pd.DataFrame({"v": [target], "t": [f"Target {target:.3f}"]}))
    .mark_text(align="right", dx=-6, fontSize=12, fontWeight="bold", color=TEXT_TARGET)
    .encode(x=alt.X("v:Q", scale=x_scale), y=alt.value(12), text="t:N")
)

# Capability indices and status annotation (top-right)
capable = cpk >= CAPABLE_CPK
annot_df = pd.DataFrame({"x": [usl]})
cap_text = (
    alt.Chart(annot_df)
    .mark_text(align="right", dx=-10, fontSize=13, fontWeight="bold", color=INK)
    .encode(x=alt.X("x:Q", scale=x_scale), y=alt.value(32), text=alt.value(f"Cp = {cp:.2f}   Cpk = {cpk:.2f}"))
)
status_text = (
    alt.Chart(annot_df)
    .mark_text(align="right", dx=-10, fontSize=12, fontWeight="bold", color=BRAND if capable else COLOR_LIMIT)
    .encode(x=alt.X("x:Q", scale=x_scale), y=alt.value(52), text=alt.value("CAPABLE" if capable else "NOT CAPABLE"))
)

# Compose
title_str = "histogram-capability · python · altair · anyplot.ai"
n_chars = len(title_str)
ratio = 67 / n_chars if n_chars > 67 else 1.0
title_fontsize = max(11, round(16 * ratio))

chart = (
    alt.layer(
        zones,
        histogram,
        curve,
        spec_rules,
        target_rule,
        mean_rule,
        lsl_label,
        usl_label,
        target_label,
        cap_text,
        status_text,
    )
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            title_str,
            fontSize=title_fontsize,
            fontWeight="bold",
            anchor="start",
            color=INK,
            offset=12,
            subtitle=f"n={n_measurements}   σ={sigma:.4f} mm   mean {mean_val:.3f} mm",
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
    .configure_axisY(grid=True, gridColor=INK, gridOpacity=0.08)
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_title(color=INK)
    .configure_legend(disable=True)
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
