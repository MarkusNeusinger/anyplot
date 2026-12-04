"""anyplot.ai
skewt-logp-atmospheric: Skew-T Log-P Atmospheric Diagram
Library: altair 6.1.0 | Python 3.13.13
Quality: pending | Updated: 2026-05-21
"""

import os
import sys


sys.path = sys.path[1:]  # prevent self-import when script is named altair.py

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

# Imprint palette: temperature and dewpoint first, then one color per reference family
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
SKEW = 60  # degrees C of horizontal shift per decade of pressure; tuned so isotherms rise at 45 degrees on screen
ISOTHERMS = range(-100, 50, 10)  # degrees C at 1000 hPa
DRY_THETA = range(250, 450, 20)  # potential temperature, K
MOIST_THETA_E = range(280, 380, 20)  # equivalent potential temperature, K
MIXING_RATIOS = [1, 2, 4, 7, 10, 15, 20]  # g/kg
P_SURFACE = 1000  # hPa, the bottom of the diagram


def skew_x(t, p):
    """Skewed x position: temperature plus a shift that grows toward the top of the diagram."""
    return t + (np.log10(P_SURFACE) - np.log10(p)) * SKEW


# Columns: set these to your table's column names
PRESSURE = "Pressure (hPa)"  # role: pressure
TEMPERATURE = "Temperature (°C)"  # role: temperature
DEWPOINT = "Dewpoint (°C)"  # role: dewpoint

# Data: replace this block with your own table, for example df = pd.read_csv("sounding.csv")
df = pd.DataFrame(
    {
        PRESSURE: [1000, 925, 850, 700, 500, 400, 300, 250, 200, 150, 100],
        TEMPERATURE: [25, 20, 15, 5, -15, -28, -45, -52, -55, -55, -55],
        DEWPOINT: [18, 15, 10, -5, -25, -38, -55, -62, -70, -75, -80],
    }
)

# Plot
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
P_TOP = df[PRESSURE].min()
SKEWED = "Skewed temperature (°C)"
SERIES = "Series"
LINE_ID = "Line"
ISOTHERM, DRY, MOIST, MIXING = "Isotherm", "Dry adiabat", "Moist adiabat", "Mixing ratio"

# Reference families: one row per vertex, one line per LINE_ID
levels = np.geomspace(P_TOP, P_SURFACE, 60)
ref_rows = []
for t0 in ISOTHERMS:
    ref_rows.append((ISOTHERM, f"iso{t0}", levels, np.full_like(levels, t0, dtype=float)))
for theta in DRY_THETA:
    ref_rows.append((DRY, f"dry{theta}", levels, theta * (levels / P_SURFACE) ** 0.286 - 273.15))
for theta_e in MOIST_THETA_E:
    ref_rows.append((MOIST, f"moist{theta_e}", levels, theta_e * (levels / P_SURFACE) ** 0.23 - 273.15))
mix_levels = np.geomspace(400, P_SURFACE, 30)
for w in MIXING_RATIOS:
    e = w * mix_levels / (622 + w)  # vapour pressure, hPa
    ln_e = np.log(e / 6.112)
    ref_rows.append((MIXING, f"mix{w}", mix_levels, 243.5 * ln_e / (17.67 - ln_e)))
ref_df = pd.concat(
    [
        pd.DataFrame({SERIES: name, LINE_ID: line_id, PRESSURE: p, SKEWED: skew_x(t, p)})
        for name, line_id, p, t in ref_rows
    ]
)

# Sounding profiles in long form, joined from the surface upward
profile_df = pd.concat(
    [
        pd.DataFrame({SERIES: name, PRESSURE: df[PRESSURE], SKEWED: skew_x(df[col], df[PRESSURE])})
        for name, col in [(TEMPERATURE, TEMPERATURE), (DEWPOINT, DEWPOINT)]
    ]
)

series_order = [TEMPERATURE, DEWPOINT, ISOTHERM, DRY, MOIST, MIXING]
series_dashes = [[1, 0], [8, 4], [4, 4], [1, 0], [6, 3], [2, 2]]
color_scale = alt.Scale(domain=series_order, range=IMPRINT_PALETTE[: len(series_order)])
dash_scale = alt.Scale(domain=series_order, range=series_dashes)
legend = alt.Legend(
    title=None, labelFontSize=11, symbolSize=300, symbolStrokeWidth=2.5, symbolType="stroke", orient="right"
)

x_lo = profile_df[SKEWED].min() - 8
x_hi = profile_df[SKEWED].max() + 38
x_enc = alt.X(
    SKEWED.translate(ESCAPE),
    type="quantitative",
    title=f"{TEMPERATURE.split(' (')[0]} (°C, skewed)",
    scale=alt.Scale(domain=[x_lo, x_hi], nice=False),
)
y_enc = alt.Y(
    PRESSURE.translate(ESCAPE),
    type="quantitative",
    title=PRESSURE,
    scale=alt.Scale(type="log", domain=[P_SURFACE, P_TOP], nice=False),
    axis=alt.Axis(values=sorted(df[PRESSURE].unique()), format="d"),
)
color_enc = alt.Color(SERIES, type="nominal", scale=color_scale, legend=legend)
dash_enc = alt.StrokeDash(SERIES, type="nominal", scale=dash_scale, legend=legend)

ref_lines = (
    alt.Chart(ref_df)
    .mark_line(opacity=0.45, strokeWidth=1.2, clip=True)
    .encode(x=x_enc, y=y_enc, detail=alt.Detail(LINE_ID, type="nominal"), color=color_enc, strokeDash=dash_enc)
)

profile_lines = (
    alt.Chart(profile_df)
    .mark_line(strokeWidth=3.5)
    .encode(
        x=x_enc,
        y=y_enc,
        order=alt.Order(PRESSURE.translate(ESCAPE), type="quantitative", sort="descending"),
        color=color_enc,
        strokeDash=dash_enc,
    )
)

profile_points = (
    alt.Chart(profile_df)
    .mark_circle(size=90, opacity=1)
    .encode(
        x=x_enc,
        y=y_enc,
        color=color_enc,
        tooltip=[
            alt.Tooltip(SERIES, type="nominal", title="Series"),
            alt.Tooltip(PRESSURE.translate(ESCAPE), type="quantitative", title=PRESSURE),
        ],
    )
)

title_text = "skewt-logp-atmospheric · python · altair · anyplot.ai"

chart = (
    alt.layer(ref_lines, profile_lines, profile_points)
    .properties(
        width=800,
        height=450,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title(title_text, fontSize=16, color=INK, anchor="middle"),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.10,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=11,
        titleFontSize=13,
    )
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, padding=8)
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
