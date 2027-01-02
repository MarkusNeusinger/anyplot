"""anyplot.ai
psychrometric-basic: Psychrometric Chart for HVAC
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import os
import sys


# Strip the script directory from sys.path so `import altair` resolves to the
# installed package, not this file (which is named altair.py).
_script_dir = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != _script_dir]

import altair as alt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from PIL import Image  # noqa: E402


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — each moist-air property family gets one canonical hue.
CLR_RH = "#009E73"  # brand green — relative humidity + saturation (first series)
CLR_WB = "#C475FD"  # lavender — wet-bulb temperature lines
CLR_ENTHALPY = "#4467A3"  # blue — constant enthalpy lines
CLR_VOL = "#BD8233"  # ochre — constant specific-volume lines
CLR_PROCESS = "#AE3030"  # matte red (semantic emphasis) — HVAC process path
CLR_COMFORT = "#2ABCCD"  # cyan — thermal comfort zone

# Constants
P_ATM = 101325  # Pa, standard sea-level atmospheric pressure

# Column names, one constant per field
T_DB = "t_db"  # role: dry_bulb_temp
W = "w"  # role: humidity_ratio
W2 = "w2"  # role: extra
RH = "rh"  # role: relative_humidity
WB = "wb"  # role: wet_bulb_temp
H = "h"  # role: enthalpy
V = "v"  # role: specific_volume
LABEL = "label"  # role: extra
RH_PCT = "rh_pct"  # role: extra
ORDER = "order"  # role: extra
SATURATION = "100%"  # the saturation curve inside the RH family

# Saturation pressure over a fine grid (ASHRAE 2017 formula), computed once.
_t_grid = np.linspace(-10, 50, 500)
_t_grid_k = _t_grid + 273.15
_p_sat_grid = np.where(
    _t_grid >= 0,
    np.exp(
        -5.8002206e3 / _t_grid_k
        + 1.3914993
        - 4.8640239e-2 * _t_grid_k
        + 4.1764768e-5 * _t_grid_k**2
        - 1.4452093e-8 * _t_grid_k**3
        + 6.5459673 * np.log(_t_grid_k)
    ),
    np.exp(
        -5.6745359e3 / _t_grid_k
        + 6.3925247
        - 9.677843e-3 * _t_grid_k
        + 6.2215701e-7 * _t_grid_k**2
        + 2.0747825e-9 * _t_grid_k**3
        - 9.484024e-13 * _t_grid_k**4
        + 4.1635019 * np.log(_t_grid_k)
    ),
)

# Data — psychrometric property curves over the -10..50 °C dry-bulb range.
t_range = np.linspace(-10, 50, 3001)
p_sat = np.interp(t_range, _t_grid, _p_sat_grid)
w_sat = 0.621945 * p_sat / (P_ATM - p_sat) * 1000  # g/kg on the saturation curve

# Relative-humidity curves (10% to 100%)
rh_curves = []
for rh_pct in range(10, 110, 10):
    p_w = (rh_pct / 100) * p_sat
    w_vals = 0.621945 * p_w / (P_ATM - p_w) * 1000  # g/kg
    for t, w in zip(t_range, w_vals, strict=True):
        if 0 < w <= 30:
            rh_curves.append({T_DB: float(t), W: float(w), RH: f"{rh_pct}%"})

rh_df = pd.DataFrame(rh_curves)

# Wet-bulb temperature lines (constant t_wb); each starts on the saturation curve at t_db = t_wb
wb_lines = []
for t_wb_val in range(0, 36, 5):
    p_sat_wb = float(np.interp(t_wb_val, _t_grid, _p_sat_grid))
    w_s_wb = 0.621945 * p_sat_wb / (P_ATM - p_sat_wb)
    for t_db in np.linspace(t_wb_val, 50, 400):
        w = ((2501 - 2.326 * t_wb_val) * w_s_wb - 1.006 * (t_db - t_wb_val)) / (2501 + 1.86 * t_db - 4.186 * t_wb_val)
        w_gkg = w * 1000
        if 0 <= w_gkg <= 30:
            wb_lines.append({T_DB: float(t_db), W: float(w_gkg), WB: f"{t_wb_val}°C"})

wb_df = pd.DataFrame(wb_lines)

# Constant-enthalpy lines (h = 1.006*t + w*(2501 + 1.86*t), solved for w), cut at the saturation curve
enthalpy_lines = []
for h_val in range(10, 120, 10):
    w_h = (h_val - 1.006 * t_range) / (2.501 + 0.00186 * t_range)
    for t_db, w_gkg, w_s in zip(t_range, w_h, w_sat, strict=True):
        if 0 <= w_gkg <= min(30, w_s):
            enthalpy_lines.append({T_DB: float(t_db), W: float(w_gkg), H: f"{h_val} kJ/kg"})

enthalpy_df = pd.DataFrame(enthalpy_lines)

# Constant specific-volume lines (v = 0.287042*T_k*(1+1.6078*w)/P, solved for w), cut at the saturation curve
vol_lines = []
for v_val in [0.78, 0.82, 0.86, 0.90, 0.94]:
    w_v = (v_val * P_ATM / 1000 / (0.287042 * (t_range + 273.15)) - 1) / 1.6078 * 1000
    for t_db, w_gkg, w_s in zip(t_range, w_v, w_sat, strict=True):
        if 0 <= w_gkg <= min(30, w_s):
            vol_lines.append({T_DB: float(t_db), W: float(w_gkg), V: f"{v_val} m³/kg"})

vol_df = pd.DataFrame(vol_lines)

# Comfort zone (20-26 °C, 30-60% RH)
comfort_temps = np.linspace(20, 26, 30)
comfort_psat = np.interp(comfort_temps, _t_grid, _p_sat_grid)
comfort_w_lo = 0.621945 * 0.30 * comfort_psat / (P_ATM - 0.30 * comfort_psat) * 1000
comfort_w_hi = 0.621945 * 0.60 * comfort_psat / (P_ATM - 0.60 * comfort_psat) * 1000
comfort_df = pd.DataFrame({T_DB: comfort_temps, W: comfort_w_lo, W2: comfort_w_hi})

# HVAC process path: cooling + dehumidification (35 °C/50% RH -> 13 °C/saturated)
t1, t2 = 35.0, 13.0
p_sat_t1, p_sat_t2 = float(np.interp(t1, _t_grid, _p_sat_grid)), float(np.interp(t2, _t_grid, _p_sat_grid))
w1 = 0.621945 * 0.50 * p_sat_t1 / (P_ATM - 0.50 * p_sat_t1) * 1000
w2 = 0.621945 * 1.00 * p_sat_t2 / (P_ATM - 1.00 * p_sat_t2) * 1000

process_points = pd.DataFrame(
    {
        T_DB: [t1, t2],
        W: [float(w1), float(w2)],
        LABEL: ["Outdoor Air (35°C, 50% RH)", "Supply Air (13°C, 100% RH)"],
        RH_PCT: ["50%", "100%"],
        ORDER: [0, 1],
    }
)

comfort_label_df = pd.DataFrame({T_DB: [23.0], W: [10.8], LABEL: ["Comfort Zone"]})

# RH labels — at the end of each curve: above the frame for curves leaving through the top,
# right of the frame for the low-RH curves that reach 50 °C first.
rh_end = rh_df.groupby(RH, sort=False).tail(1)
rh_end = rh_end.copy()
rh_end[LABEL] = rh_end[RH]
rh_top_all = rh_end[(rh_end[W] > 29) & (rh_end[RH] != SATURATION)][[T_DB, W, LABEL]]
rh_top_df = rh_top_all.iloc[1::2]  # 90%, 70%, 50% stay on the lower row
rh_top_high_df = rh_top_all.iloc[0::2]  # 80%, 60%, 40% stand one row higher
rh_sat_label_df = rh_end[rh_end[RH] == SATURATION][[T_DB, W, LABEL]]
rh_right_df = rh_end[rh_end[W] <= 29][[T_DB, W, LABEL]]

# Wet-bulb labels — placed in the interior along each line, away from the saturation crowd.
# Per-line anchor offsets: 25 °C steps left to clear the red process marker (~35 °C, 17.8 g/kg);
# 30 °C steps right to descend out of the crowded saturation apex.
wb_label_offset = {25: 4, 30: 11}
wb_labels_data = []
for t_wb_val in range(0, 36, 5):
    p_sat_wb = float(np.interp(t_wb_val, _t_grid, _p_sat_grid))
    w_s_wb = 0.621945 * p_sat_wb / (P_ATM - p_sat_wb)
    t_at = t_wb_val + wb_label_offset.get(t_wb_val, 7)
    w_at = (
        ((2501 - 2.326 * t_wb_val) * w_s_wb - 1.006 * (t_at - t_wb_val))
        / (2501 + 1.86 * t_at - 4.186 * t_wb_val)
        * 1000
    )
    if 0 < w_at <= 28:
        wb_labels_data.append({T_DB: float(t_at), W: float(w_at), LABEL: f"{t_wb_val}°C WB"})

wb_label_df = pd.DataFrame(wb_labels_data)

# Enthalpy labels — at the saturation end of the line (its lead end), just outside the curve
enthalpy_end = enthalpy_df.groupby(H, sort=False).head(1)
enthalpy_end = enthalpy_end.copy()
enthalpy_end[LABEL] = enthalpy_end[H]
enthalpy_label_df = enthalpy_end[enthalpy_end[W] < 29][[T_DB, W, LABEL]]

# Volume labels — at the saturation end of each line, just outside the curve
vol_end = vol_df.groupby(V, sort=False).head(1)
vol_end = vol_end.copy()
vol_end[LABEL] = vol_end[V]
# The 0.78 line ends beside the 10 kJ/kg label, the 0.94 line at the top edge: each gets its own anchor
vol_low_df = vol_end[vol_end[V] == "0.78 m³/kg"][[T_DB, W, LABEL]]
vol_top_df = vol_df[(vol_df[V] == "0.94 m³/kg") & (vol_df[W] <= 26)].head(1).copy()
vol_top_df[LABEL] = vol_top_df[V]
vol_top_df = vol_top_df[[T_DB, W, LABEL]]
vol_label_df = vol_end[(vol_end[W] <= 29) & (vol_end[V] != "0.78 m³/kg")][[T_DB, W, LABEL]]

# Plot
x_scale = alt.Scale(domain=[-10, 50])
y_scale = alt.Scale(domain=[0, 30])

# Comfort zone shaded band
comfort = (
    alt.Chart(comfort_df)
    .mark_area(opacity=0.18, color=CLR_COMFORT)
    .encode(
        x=alt.X(T_DB, type="quantitative", scale=x_scale), y=alt.Y(W, type="quantitative", scale=y_scale), y2=alt.Y2(W2)
    )
)

comfort_label = (
    alt.Chart(comfort_label_df)
    .mark_text(fontSize=12, color=CLR_COMFORT, fontWeight="bold", fontStyle="italic")
    .encode(
        x=alt.X(T_DB, type="quantitative", scale=x_scale),
        y=alt.Y(W, type="quantitative", scale=y_scale),
        text=alt.Text(LABEL, type="nominal"),
    )
)

# Specific-volume lines (ochre)
vol_chart = (
    alt.Chart(vol_df)
    .mark_line(strokeWidth=1.2, strokeDash=[2, 4], opacity=0.65, color=CLR_VOL)
    .encode(
        x=alt.X(T_DB, type="quantitative", scale=x_scale),
        y=alt.Y(W, type="quantitative", scale=y_scale),
        detail=alt.Detail(V, type="nominal"),
    )
)

vol_text = (
    alt.Chart(vol_label_df)
    .mark_text(fontSize=10, color=CLR_VOL, align="right", dx=-3, dy=-8, fontWeight="bold")
    .encode(
        x=alt.X(T_DB, type="quantitative", scale=x_scale),
        y=alt.Y(W, type="quantitative", scale=y_scale),
        text=alt.Text(LABEL, type="nominal"),
    )
)

vol_text_low = (
    alt.Chart(vol_low_df)
    .mark_text(fontSize=10, color=CLR_VOL, align="right", dx=-3, dy=-24, fontWeight="bold")
    .encode(
        x=alt.X(T_DB, type="quantitative", scale=x_scale),
        y=alt.Y(W, type="quantitative", scale=y_scale),
        text=alt.Text(LABEL, type="nominal"),
    )
)

vol_text_in = (
    alt.Chart(vol_top_df)
    .mark_text(fontSize=10, color=CLR_VOL, align="left", dx=5, dy=0, fontWeight="bold")
    .encode(
        x=alt.X(T_DB, type="quantitative", scale=x_scale),
        y=alt.Y(W, type="quantitative", scale=y_scale),
        text=alt.Text(LABEL, type="nominal"),
    )
)

# Constant-enthalpy lines (blue)
enthalpy_chart = (
    alt.Chart(enthalpy_df)
    .mark_line(strokeWidth=1.2, strokeDash=[4, 5], opacity=0.7, color=CLR_ENTHALPY)
    .encode(
        x=alt.X(T_DB, type="quantitative", scale=x_scale),
        y=alt.Y(W, type="quantitative", scale=y_scale),
        detail=alt.Detail(H, type="nominal"),
    )
)

enthalpy_text = (
    alt.Chart(enthalpy_label_df)
    .mark_text(fontSize=10, color=CLR_ENTHALPY, align="right", dx=-3, dy=-4, fontWeight="bold")
    .encode(
        x=alt.X(T_DB, type="quantitative", scale=x_scale),
        y=alt.Y(W, type="quantitative", scale=y_scale),
        text=alt.Text(LABEL, type="nominal"),
    )
)

# Wet-bulb lines (lavender)
wb_chart = (
    alt.Chart(wb_df)
    .mark_line(strokeWidth=1.2, strokeDash=[6, 4], opacity=0.7, color=CLR_WB)
    .encode(
        x=alt.X(T_DB, type="quantitative", scale=x_scale),
        y=alt.Y(W, type="quantitative", scale=y_scale),
        detail=alt.Detail(WB, type="nominal"),
        tooltip=[
            alt.Tooltip(T_DB, type="quantitative", title="Dry-Bulb (°C)", format=".1f"),
            alt.Tooltip(W, type="quantitative", title="Humidity (g/kg)", format=".1f"),
            alt.Tooltip(WB, type="nominal", title="Wet-Bulb Temp"),
        ],
    )
)

wb_text = (
    alt.Chart(wb_label_df)
    .mark_text(fontSize=11, color=CLR_WB, align="left", dx=2, dy=-5, fontWeight="bold")
    .encode(
        x=alt.X(T_DB, type="quantitative", scale=x_scale),
        y=alt.Y(W, type="quantitative", scale=y_scale),
        text=alt.Text(LABEL, type="nominal"),
    )
)

# Relative-humidity curves (10%-90%, brand green, lighter than saturation)
other_rh_df = rh_df[rh_df[RH] != SATURATION]
rh_chart = (
    alt.Chart(other_rh_df)
    .mark_line(strokeWidth=1.5, opacity=0.5, color=CLR_RH)
    .encode(
        x=alt.X(T_DB, type="quantitative", scale=x_scale),
        y=alt.Y(W, type="quantitative", scale=y_scale),
        detail=alt.Detail(RH, type="nominal"),
        tooltip=[
            alt.Tooltip(T_DB, type="quantitative", title="Dry-Bulb (°C)", format=".1f"),
            alt.Tooltip(W, type="quantitative", title="Humidity (g/kg)", format=".1f"),
            alt.Tooltip(RH, type="nominal", title="Relative Humidity"),
        ],
    )
)

# Saturation curve (100% RH) — the prominent upper boundary
sat_df = rh_df[rh_df[RH] == SATURATION]
saturation = (
    alt.Chart(sat_df)
    .mark_line(strokeWidth=3.5, color=CLR_RH)
    .encode(
        x=alt.X(T_DB, type="quantitative", scale=x_scale, title="Dry-Bulb Temperature (°C)"),
        y=alt.Y(W, type="quantitative", scale=y_scale, title="Humidity Ratio (g/kg)"),
    )
)

rh_text_top = (
    alt.Chart(rh_top_df)
    .mark_text(fontSize=12, color=CLR_RH, fontWeight="bold", align="center", dy=-9)
    .encode(
        x=alt.X(T_DB, type="quantitative", scale=x_scale),
        y=alt.Y(W, type="quantitative", scale=y_scale),
        text=alt.Text(LABEL, type="nominal"),
    )
)

rh_text_top_high = (
    alt.Chart(rh_top_high_df)
    .mark_text(fontSize=12, color=CLR_RH, fontWeight="bold", align="center", dy=-22)
    .encode(
        x=alt.X(T_DB, type="quantitative", scale=x_scale),
        y=alt.Y(W, type="quantitative", scale=y_scale),
        text=alt.Text(LABEL, type="nominal"),
    )
)

rh_text_sat = (
    alt.Chart(rh_sat_label_df)
    .mark_text(fontSize=13, color=CLR_RH, fontWeight="bold", align="right", dx=6, dy=-9)
    .encode(
        x=alt.X(T_DB, type="quantitative", scale=x_scale),
        y=alt.Y(W, type="quantitative", scale=y_scale),
        text=alt.Text(LABEL, type="nominal"),
    )
)

rh_text_right = (
    alt.Chart(rh_right_df)
    .mark_text(fontSize=13, color=CLR_RH, fontWeight="bold", align="left", dx=6)
    .encode(
        x=alt.X(T_DB, type="quantitative", scale=x_scale),
        y=alt.Y(W, type="quantitative", scale=y_scale),
        text=alt.Text(LABEL, type="nominal"),
    )
)

# HVAC process path (matte red) — focal point with state-point markers
process_line = (
    alt.Chart(process_points)
    .mark_line(strokeWidth=3.5, color=CLR_PROCESS, point=alt.OverlayMarkDef(size=130, filled=True, color=CLR_PROCESS))
    .encode(
        x=alt.X(T_DB, type="quantitative", scale=x_scale),
        y=alt.Y(W, type="quantitative", scale=y_scale),
        order=alt.Order(ORDER, type="quantitative"),
        tooltip=[
            alt.Tooltip(LABEL, type="nominal", title="State Point"),
            alt.Tooltip(T_DB, type="quantitative", title="Dry-Bulb (°C)", format=".1f"),
            alt.Tooltip(W, type="quantitative", title="Humidity (g/kg)", format=".1f"),
            alt.Tooltip(RH_PCT, type="nominal", title="RH"),
        ],
    )
)

outdoor_label = (
    alt.Chart(process_points[process_points[ORDER] == 0])
    .mark_text(fontSize=11, fontWeight="bold", color=CLR_PROCESS, align="left", dx=12, dy=26)
    .encode(
        x=alt.X(T_DB, type="quantitative", scale=x_scale),
        y=alt.Y(W, type="quantitative", scale=y_scale),
        text=alt.Text(LABEL, type="nominal"),
    )
)

supply_label = (
    alt.Chart(process_points[process_points[ORDER] == 1])
    .mark_text(fontSize=11, fontWeight="bold", color=CLR_PROCESS, align="right", dx=-40, dy=-36)
    .encode(
        x=alt.X(T_DB, type="quantitative", scale=x_scale),
        y=alt.Y(W, type="quantitative", scale=y_scale),
        text=alt.Text(LABEL, type="nominal"),
    )
)

# Layer all elements (faint property grids first, prominent features last)
chart = (
    alt.layer(
        comfort,
        vol_chart,
        enthalpy_chart,
        wb_chart,
        rh_chart,
        saturation,
        vol_text,
        enthalpy_text,
        wb_text,
        rh_text_top,
        rh_text_top_high,
        vol_text_low,
        vol_text_in,
        rh_text_sat,
        rh_text_right,
        comfort_label,
        process_line,
        outdoor_label,
        supply_label,
    )
    .properties(
        width=800,
        height=450,
        padding={"left": 10, "right": 40, "top": 44, "bottom": 10},
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title(
            text="psychrometric-basic · python · altair · anyplot.ai",
            fontSize=16,
            anchor="middle",
            color=INK,
            subtitle="Standard Atmosphere (101.325 kPa) · Moist-Air Properties for HVAC",
            subtitleFontSize=11,
            subtitleColor=INK_SOFT,
            offset=10,
        ),
    )
    .configure_view(strokeWidth=0, fill=PAGE_BG)
    .configure_axis(
        labelFontSize=10,
        titleFontSize=12,
        titleColor=INK,
        labelColor=INK_SOFT,
        grid=True,
        gridOpacity=0.15,
        gridColor=INK,
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
    )
)

# Save — interactive HTML untouched; PNG padded to the exact canonical target.
chart.save(f"plot-{THEME}.html")
chart.save(f"plot-{THEME}.png", scale_factor=4.0)

TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
_w, _h = _img.size
if _w > TW or _h > TH:
    raise SystemExit(
        f"altair vl-convert produced {_w}×{_h}, exceeds target {TW}×{TH}. "
        f"Shrink chart .properties(width=, height=) values and re-render."
    )
if _w < TW or _h < TH:
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _w) // 2, (TH - _h) // 2))
    _canvas.save(f"plot-{THEME}.png")
