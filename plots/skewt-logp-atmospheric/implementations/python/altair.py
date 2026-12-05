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

# Imprint palette: all eight positions, one per series in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
SKEW = 60.0  # degrees C of rightward shift per decade of pressure; sets the isotherm angle
SERIES = ["Temperature", "Dewpoint", "Isotherm", "Dry adiabat", "Moist adiabat", "Mixing ratio"]
DASHES = [[1, 0], [8, 4], [4, 4], [1, 0], [6, 3], [2, 2]]
ISOTHERM_STEP = 10  # degrees C between isotherms
THETA_K = np.arange(250, 470, 20)  # dry adiabats: potential temperature in K
MOIST_START_C = np.arange(-10, 40, 5)  # moist adiabats: temperature in C at the surface
MIXING_G_KG = [1, 2, 4, 7, 10, 16, 24]  # mixing ratio lines in g/kg
MIXING_TOP_HPA = 600  # mixing ratio lines stop here, as on the standard diagram
RD, CP, LV, EPS = 287.04, 1005.7, 2.501e6, 0.622  # gas constant, heat capacity, latent heat, mass ratio


def skew_x(temp_c, pressure_hpa, surface_hpa):
    """Plot position of a temperature at a pressure: the isotherms lean right with height."""
    return temp_c + SKEW * np.log10(surface_hpa / pressure_hpa)


# Columns: set these to your table's column names
PRESSURE = "Pressure (hPa)"  # role: pressure
TEMPERATURE = "Temperature (°C)"  # role: temperature
DEWPOINT = "Dewpoint (°C)"  # role: dewpoint

# Data: replace this block with your own table, for example df = pd.read_csv("sounding.csv")
key_p = np.array([1000, 925, 850, 700, 500, 400, 300, 250, 200, 150, 100])
key_t = np.array([25, 20, 15, 5, -15, -28, -45, -52, -55, -55, -55])
key_td = np.array([18, 15, 10, -5, -25, -38, -55, -62, -70, -75, -80])
neg_log_key = -np.log(key_p)  # ascending, as np.interp needs
neg_log_p = np.concatenate([np.linspace(neg_log_key[i], neg_log_key[i + 1], 3)[:-1] for i in range(len(key_p) - 1)])
neg_log_p = np.append(neg_log_p, neg_log_key[-1])  # 31 levels, surface first
rng = np.random.default_rng(7)
df = pd.DataFrame(
    {
        PRESSURE: np.exp(-neg_log_p).round(1),
        TEMPERATURE: np.interp(neg_log_p, neg_log_key, key_t) + rng.normal(0, 0.4, len(neg_log_p)),
        DEWPOINT: np.interp(neg_log_p, neg_log_key, key_td),
    }
)
df[DEWPOINT] = np.minimum(df[DEWPOINT] + rng.normal(0, 0.6, len(df)), df[TEMPERATURE] - 0.5)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
SKEWED = "Temperature (°C, skewed)"
SERIES_COL = "Series"
LINE_ID = "line_id"

p_surface, p_top = df[PRESSURE].max(), df[PRESSURE].min()
grid_p = np.geomspace(p_surface, p_top, 80)

ref_parts = []
for t0 in np.arange(-120, 60, ISOTHERM_STEP):
    ref_parts.append((SERIES[2], f"iso{t0}", grid_p, np.full_like(grid_p, t0, dtype=float)))
for theta in THETA_K:
    ref_parts.append((SERIES[3], f"dry{theta}", grid_p, theta * (grid_p / p_surface) ** (RD / CP) - 273.15))

# Moist adiabats: integrate the pseudo-adiabatic lapse rate upward from the surface
temp_k = MOIST_START_C + 273.15
moist = [temp_k - 273.15]
for p_now, p_next in zip(grid_p[:-1], grid_p[1:], strict=True):
    e_sat = 6.112 * np.exp(17.67 * (temp_k - 273.15) / (temp_k - 273.15 + 243.5))
    r_sat = EPS * e_sat / (p_now - e_sat)
    dt_dlnp = (RD * temp_k + LV * r_sat) / (CP + LV**2 * r_sat * EPS / (RD * temp_k**2))
    temp_k = temp_k + dt_dlnp * np.log(p_next / p_now)
    moist.append(temp_k - 273.15)
moist = np.array(moist)
for k, t_start in enumerate(MOIST_START_C):
    ref_parts.append((SERIES[4], f"moist{t_start}", grid_p, moist[:, k]))

# Mixing ratio lines: dewpoint at which saturation holds w g/kg of vapour
mix_p = grid_p[grid_p >= MIXING_TOP_HPA]
for w in MIXING_G_KG:
    ln_e = np.log(w * mix_p / (622 + w) / 6.112)
    ref_parts.append((SERIES[5], f"mix{w}", mix_p, 243.5 * ln_e / (17.67 - ln_e)))

ref_df = pd.concat(
    [
        pd.DataFrame(
            {SERIES_COL: label, LINE_ID: line_id, PRESSURE: p, SKEWED: skew_x(t, p, p_surface), TEMPERATURE: t}
        )
        for label, line_id, p, t in ref_parts
    ]
)

prof_df = pd.concat(
    [
        pd.DataFrame(
            {
                SERIES_COL: label,
                PRESSURE: df[PRESSURE],
                SKEWED: skew_x(df[column], df[PRESSURE], p_surface),
                TEMPERATURE: df[column],
            }
        )
        for label, column in zip(SERIES[:2], [TEMPERATURE, DEWPOINT], strict=True)
    ]
)

x_domain = [prof_df[SKEWED].min() - 12, prof_df[SKEWED].max() + 22]
x_enc = alt.X(
    SKEWED.translate(ESCAPE), type="quantitative", title=TEMPERATURE, scale=alt.Scale(domain=x_domain, nice=False)
)
y_enc = alt.Y(
    PRESSURE.translate(ESCAPE),
    type="quantitative",
    title=PRESSURE,
    scale=alt.Scale(type="log", domain=[p_surface, p_top]),
    axis=alt.Axis(values=[1000, 850, 700, 500, 400, 300, 200, 100], format="~d"),
)
color_scale = alt.Scale(domain=SERIES, range=IMPRINT_PALETTE)
dash_scale = alt.Scale(type="ordinal", domain=SERIES, range=DASHES)
legend = alt.Legend(
    title=None,
    orient="right",
    symbolType="stroke",
    symbolStrokeWidth=3,
    symbolSize=500,
    symbolOpacity=1,
    labelFontSize=11,
    offset=8,
)

series_color = alt.Color(SERIES_COL, type="nominal", scale=color_scale, legend=legend)
series_dash = alt.StrokeDash(SERIES_COL, type="ordinal", scale=dash_scale, legend=legend)

ref_lines = (
    alt.Chart(ref_df)
    .mark_line(opacity=0.5, strokeWidth=1.1, clip=True)
    .encode(x=x_enc, y=y_enc, detail=alt.Detail(LINE_ID, type="nominal"), color=series_color, strokeDash=series_dash)
)

prof_lines = (
    alt.Chart(prof_df)
    .mark_line(strokeWidth=3.5, clip=True)
    .encode(
        x=x_enc,
        y=y_enc,
        order=alt.Order(PRESSURE.translate(ESCAPE), type="quantitative", sort="descending"),
        color=series_color,
        strokeDash=series_dash,
        tooltip=[
            alt.Tooltip(SERIES_COL, type="nominal", title="Series"),
            alt.Tooltip(PRESSURE.translate(ESCAPE), type="quantitative", title=PRESSURE),
            alt.Tooltip(TEMPERATURE.translate(ESCAPE), type="quantitative", title=TEMPERATURE, format=".1f"),
        ],
    )
)

prof_points = (
    alt.Chart(prof_df)
    .mark_circle(size=55, opacity=1, clip=True)
    .encode(x=x_enc, y=y_enc, color=alt.Color(SERIES_COL, type="nominal", scale=color_scale, legend=None))
)

title_text = "skewt-logp-atmospheric · python · altair · anyplot.ai"

chart = (
    alt.layer(ref_lines, prof_lines, prof_points)
    .resolve_scale(color="shared", strokeDash="shared")
    .properties(
        width=800,
        height=450,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title(title_text, fontSize=16, color=INK, anchor="middle"),
    )
    .configure_view(fill=PAGE_BG, stroke=INK_SOFT)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.10,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=12,
    )
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK)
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
