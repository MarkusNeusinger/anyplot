"""anyplot.ai
climograph-walter-lieth: Walter-Lieth Climate Diagram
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

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
# Semantic picks from the palette: heat red, water blue, frost cyan
TEMP_COLOR = IMPRINT_PALETTE[4]
PRECIP_COLOR = IMPRINT_PALETTE[2]
FROST_COLOR = IMPRINT_PALETTE[5]

# Constants
PERHUMID_MM = 100  # Walter-Lieth: above this the precipitation scale is compressed and filled solid
MM_PER_DEGREE = 2  # Walter-Lieth scaling: 10 degC lines up with 20 mm
ARID_OPACITY = 0.45 if THEME == "dark" else 0.22
HUMID_OPACITY = 0.55 if THEME == "dark" else 0.22
PERHUMID_OPACITY = 0.7
FROST_MIN_HEIGHT = 2.0  # degC; keeps a near-zero frost month visible

# Columns: set these to your table's column names
MONTH = "Month"  # role: month
TEMPERATURE = "Temperature (°C)"  # role: temperature
PRECIPITATION = "Precipitation (mm)"  # role: precipitation
STATION = "Station"  # role: station_name
ELEVATION = "Elevation (m)"  # role: elevation

# Data: replace this block with your own table, for example df = pd.read_csv("climate_normals.csv")
# Zelvarna: an invented station with invented monthly normals for 1991-2020, one row per month
df = pd.DataFrame(
    {
        MONTH: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
        TEMPERATURE: [-0.2, 1.3, 5.8, 11.3, 16.0, 20.0, 23.4, 23.4, 18.3, 12.5, 6.3, 2.0],
        PRECIPITATION: [39.0, 32.0, 37.0, 43.0, 51.0, 37.0, 15.0, 10.0, 19.0, 28.0, 37.0, 43.0],
        STATION: ["Zelvarna"] * 12,
        ELEVATION: [891] * 12,
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
POS, PRECIP_T, TEMP_Y = "pos", "precip_t", "temp_y"

n_months = len(df)
months = df[MONTH].tolist()
df[POS] = np.arange(1, n_months + 1)
df[PRECIP_T] = df[PRECIPITATION] / MM_PER_DEGREE  # precipitation on the temperature scale
perhumid_t = PERHUMID_MM / MM_PER_DEGREE

# Axis domains: temperature in whole tens, precipitation exactly 2x, reaching the perhumid line
t_low = np.floor(min(df[TEMPERATURE].min(), 0) / 10) * 10
t_high = max(perhumid_t, np.ceil(max(df[TEMPERATURE].max(), df[PRECIP_T].max()) / 10) * 10)
temp_scale = alt.Scale(domain=[float(t_low), float(t_high)], nice=False)
precip_scale = alt.Scale(domain=[float(t_low * MM_PER_DEGREE), float(t_high * MM_PER_DEGREE)], nice=False)
left_ticks = [float(v) for v in np.arange(t_low, t_high + 1, 10)]
right_ticks = [float(v) for v in np.arange(0, PERHUMID_MM, 20)] + [float(PERHUMID_MM)]

# Fills on a fine grid, so humid and arid switch exactly where the two curves cross
grid = np.linspace(1, n_months, (n_months - 1) * 40 + 1)
g_temp = np.interp(grid, df[POS], df[TEMPERATURE])
g_prec = np.interp(grid, df[POS], df[PRECIP_T])
fills = pd.DataFrame(
    {
        POS: grid,
        # arid: temperature above precipitation, band between the curves (zero height elsewhere)
        "arid_lo": np.minimum(g_temp, g_prec),
        "arid_hi": g_temp,
        # humid: precipitation above temperature, band up to the perhumid line
        "humid_lo": g_temp,
        "humid_hi": np.where(g_prec > g_temp, np.minimum(g_prec, perhumid_t), g_temp),
        # perhumid: solid band above the compression threshold
        "phum_lo": np.full_like(grid, perhumid_t),
        "phum_hi": np.maximum(g_prec, perhumid_t),
    }
)

# Frost months: cyan blocks just below the baseline at their months
frost = df[df[TEMPERATURE] < 0].copy()
frost["x0"] = frost[POS] - 0.45
frost["x1"] = frost[POS] + 0.45
frost["y_low"] = np.minimum(frost[TEMPERATURE], -FROST_MIN_HEIGHT)

# Shared x encoding: month positions with month names as labels
x_scale = alt.Scale(domain=[0.5, n_months + 0.5], nice=False)
x_axis = alt.Axis(
    title=None,
    values=list(range(1, n_months + 1)),
    labelExpr=f"{months}[datum.value - 1]",
    labelFontSize=11,
    labelColor=INK_SOFT,
    domainColor=INK_SOFT,
    tickColor=INK_SOFT,
    grid=False,
)
x_enc = alt.X(f"{POS}:Q", scale=x_scale, axis=x_axis)
x_plain = x_enc  # every layer repeats the axis: a layer with axis=None would hide it

left_axis = alt.Axis(
    title=TEMPERATURE,
    titleColor=TEMP_COLOR,
    titleFontSize=12,
    labelFontSize=11,
    orient="left",
    values=left_ticks,
    labelColor=INK_SOFT,
    domainColor=INK_SOFT,
    tickColor=INK_SOFT,
    gridColor=INK,
    gridOpacity=0.1,
)
right_axis = alt.Axis(
    title=PRECIPITATION,
    titleColor=PRECIP_COLOR,
    titleFontSize=12,
    labelFontSize=11,
    orient="right",
    values=right_ticks,
    labelColor=INK_SOFT,
    domainColor=INK_SOFT,
    tickColor=INK_SOFT,
    grid=False,
)


def y_area(lo, hi, color, opacity):
    return (
        alt.Chart(fills)
        .mark_area(color=color, opacity=opacity)
        .encode(x=x_plain, y=alt.Y(f"{lo}:Q", scale=temp_scale, axis=None), y2=alt.Y2(f"{hi}:Q"))
    )


arid_fill = y_area("arid_lo", "arid_hi", TEMP_COLOR, ARID_OPACITY)
humid_fill = y_area("humid_lo", "humid_hi", PRECIP_COLOR, HUMID_OPACITY)
phum_fill = y_area("phum_lo", "phum_hi", PRECIP_COLOR, PERHUMID_OPACITY)

frost_blocks = (
    alt.Chart(frost)
    .mark_rect(color=FROST_COLOR, opacity=0.6)
    .encode(
        x=alt.X("x0:Q", scale=x_scale, axis=x_axis),
        x2="x1:Q",
        y=alt.Y("y_low:Q", scale=temp_scale, axis=None),
        y2=alt.Y2(datum=0),
    )
)

zero_rule = (
    alt.Chart(pd.DataFrame({"y": [0.0]}))
    .mark_rule(color=INK_SOFT, strokeWidth=0.9, strokeDash=[4, 4])
    .encode(y=alt.Y("y:Q", scale=temp_scale, axis=None))
)
perhumid_rule = (
    alt.Chart(pd.DataFrame({"y": [perhumid_t]}))
    .mark_rule(color=PRECIP_COLOR, strokeWidth=0.9, strokeDash=[2, 3])
    .encode(y=alt.Y("y:Q", scale=temp_scale, axis=None))
)

base = alt.Chart(df)
precip_line = base.mark_line(
    color=PRECIP_COLOR, strokeWidth=2.8, point=alt.OverlayMarkDef(size=40, filled=True, color=PRECIP_COLOR)
).encode(
    x=x_plain,
    y=alt.Y(f"{PRECIP_T}:Q", scale=temp_scale, axis=None),
    tooltip=[
        alt.Tooltip(MONTH.translate(ESCAPE), type="nominal", title=MONTH),
        alt.Tooltip(PRECIPITATION.translate(ESCAPE), type="quantitative", title=PRECIPITATION, format=".0f"),
    ],
)
temp_line = base.mark_line(
    color=TEMP_COLOR, strokeWidth=2.8, point=alt.OverlayMarkDef(size=40, filled=True, color=TEMP_COLOR)
).encode(
    x=x_enc,
    y=alt.Y(TEMPERATURE.translate(ESCAPE), type="quantitative", scale=temp_scale, axis=left_axis),
    tooltip=[
        alt.Tooltip(MONTH.translate(ESCAPE), type="nominal", title=MONTH),
        alt.Tooltip(TEMPERATURE.translate(ESCAPE), type="quantitative", title=TEMPERATURE, format=".1f"),
    ],
)
# Invisible layer that carries the right-hand precipitation axis on its own scale
right_layer = base.mark_point(opacity=0, size=0).encode(
    x=x_plain, y=alt.Y(PRECIPITATION.translate(ESCAPE), type="quantitative", scale=precip_scale, axis=right_axis)
)

# Header: station, elevation, annual mean temperature and annual precipitation total
title_str = "climograph-walter-lieth · python · altair · anyplot.ai"
title_fs = round(16 * min(1.0, 67 / len(title_str)))
subtitle_str = (
    f"{df[STATION].iloc[0]}  ·  {df[ELEVATION].iloc[0]:.0f} m a.s.l.  ·  1991–2020  ·  "
    f"T̄ = {df[TEMPERATURE].mean():.1f} °C  ·  P = {df[PRECIPITATION].sum():.0f} mm"
)

chart = (
    alt.layer(
        frost_blocks, arid_fill, humid_fill, phum_fill, zero_rule, perhumid_rule, precip_line, temp_line, right_layer
    )
    .resolve_scale(y="independent")
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            text=title_str,
            subtitle=subtitle_str,
            fontSize=title_fs,
            subtitleFontSize=12,
            color=INK,
            subtitleColor=INK_MUTED,
            anchor="start",
        ),
    )
    .configure_view(fill=PAGE_BG, stroke=INK_SOFT, strokeWidth=0.5)
    .configure_axis(labelColor=INK_SOFT, titleColor=INK, domainColor=INK_SOFT, tickColor=INK_SOFT)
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
