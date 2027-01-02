"""anyplot.ai
psychrometric-basic: Psychrometric Chart for HVAC
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-17
"""

import base64
import os
import time
from pathlib import Path

import numpy as np
from bokeh.io import output_file, save
from bokeh.models import Arrow, Band, ColumnDataSource, HoverTool, Label, Title, VeeHead
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme-adaptive chrome (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — each psychrometric property family gets one hue.
RH_COLOR = "#009E73"  # brand green — relative humidity (first series, always #009E73)
WB_COLOR = "#4467A3"  # blue — wet-bulb temperature (cool/temperature cue)
ENTH_COLOR = "#C475FD"  # lavender — enthalpy
SV_COLOR = "#BD8233"  # ochre — specific volume
COMFORT_COLOR = "#2ABCCD"  # cyan — comfort-zone region
PROCESS_COLOR = "#AE3030"  # matte red — highlighted HVAC process path

# Constants — standard sea-level atmosphere
P_ATM = 101325.0  # Pa
# ASHRAE saturation-pressure coefficients (over liquid water, t >= 0 °C)
C8, C9, C10, C11, C12, C13 = (-5.8002206e3, 1.3914993, -4.8640239e-2, 4.1764768e-5, -1.4452093e-8, 6.5459673)
# Over ice (t < 0 °C)
C1, C2, C3, C4, C5, C6, C7 = (
    -5.6745359e3,
    6.3925247,
    -9.677843e-3,
    6.2215701e-7,
    2.0747825e-9,
    -9.484024e-13,
    4.1635019,
)

# Data — saturation vapor pressure across the dry-bulb range
t_db = np.linspace(-10, 45, 1101)
tk = t_db + 273.15
psat = np.where(
    tk >= 273.15,
    np.exp(C8 / tk + C9 + C10 * tk + C11 * tk**2 + C12 * tk**3 + C13 * np.log(tk)),
    np.exp(C1 / tk + C2 + C3 * tk + C4 * tk**2 + C5 * tk**3 + C6 * tk**4 + C7 * np.log(tk)),
)
# Every other section looks its saturation pressure up on this one curve.
w_sat = 0.621945 * psat / (P_ATM - psat) * 1000.0  # g/kg at 100 % RH

# Plot
title = "psychrometric-basic · python · bokeh · anyplot.ai"
p = figure(
    width=3200,
    height=1800,
    title=title,
    x_axis_label="Dry-Bulb Temperature (°C)",
    y_axis_label="Humidity Ratio (g water / kg dry air)",
    toolbar_location=None,
    x_range=(-10, 45),
    y_range=(0, 30),
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=130,
    min_border_right=70,
)

# --- Relative-humidity curves (10 % to 100 %) ---
rh_label_x = {10: 36, 20: 42, 30: 40, 40: 38, 50: 36, 60: 34, 70: 31, 80: 28, 90: 25, 100: 21}
for rh_pct in range(10, 101, 10):
    pw = (rh_pct / 100.0) * psat
    w = 0.621945 * pw / (P_ATM - pw) * 1000.0
    mask = (w >= 0) & (w <= 30)
    t_plot, w_plot = t_db[mask], w[mask]
    is_sat = rh_pct == 100
    source = ColumnDataSource(
        data={"t": t_plot, "w": w_plot, "family": [f"{rh_pct} % relative humidity"] * len(t_plot)}
    )
    p.line(
        "t",
        "w",
        source=source,
        line_color=RH_COLOR,
        line_width=6.0 if is_sat else 2.6,
        line_alpha=1.0 if is_sat else 0.55,
    )
    target = rh_label_x[rh_pct]
    idx = int(np.argmin(np.abs(t_plot - target)))
    if w_plot[idx] > 28.5:
        idx = int(np.argmin(np.abs(w_plot - 27.5)))
    p.add_layout(
        Label(
            x=t_plot[idx],
            y=w_plot[idx],
            text=f"{rh_pct}%",
            text_font_size="26pt" if is_sat else "22pt",
            text_color=RH_COLOR,
            text_font_style="bold" if is_sat else "normal",
            x_offset=8 if not is_sat else 28,
            y_offset=-2 if not is_sat else -26,
        )
    )

# --- Wet-bulb temperature lines (diagonal, upper-left to lower-right) ---
for twb in [5, 10, 15, 20, 25, 30]:
    ws_wb = np.interp(twb, t_db, w_sat)
    t_range = np.linspace(twb, 45, 200)
    w = ws_wb - 1.006 * (t_range - twb) / (2501.0 - 2.326 * twb) * 1000.0
    mask = (w >= 0) & (w <= 30)
    t_plot, w_plot = t_range[mask], w[mask]
    if t_plot.size < 2:
        continue
    source = ColumnDataSource(data={"t": t_plot, "w": w_plot, "family": [f"{twb} °C wet-bulb"] * len(t_plot)})
    p.line("t", "w", source=source, line_color=WB_COLOR, line_width=2.2, line_alpha=0.7, line_dash="dashed")
    # Label on the empty side of the saturation curve, right-aligned to the line's start
    p.add_layout(
        Label(
            x=t_plot[0],
            y=w_plot[0],
            text=f"{twb}°C wb",
            text_font_size="25pt",
            text_color=WB_COLOR,
            text_align="right",
            x_offset=-10,
            y_offset=6,
        )
    )

# --- Enthalpy lines (oblique, kJ/kg dry air) ---
for h in [20, 40, 60, 80]:
    t_range = t_db
    w = (h - 1.006 * t_range) / (2501.0 + 1.86 * t_range) * 1000.0
    mask = (w >= 0) & (w <= 30) & (w <= w_sat)
    t_plot, w_plot = t_range[mask], w[mask]
    if t_plot.size < 2:
        continue
    source = ColumnDataSource(data={"t": t_plot, "w": w_plot, "family": [f"{h} kJ/kg enthalpy"] * len(t_plot)})
    p.line("t", "w", source=source, line_color=ENTH_COLOR, line_width=3.2, line_alpha=0.9, line_dash="dotted")
    # Label at the line's end on the saturation curve, on the empty side above it,
    # stacked over the wet-bulb label that starts at nearly the same point
    p.add_layout(
        Label(
            x=t_plot[0],
            y=w_plot[0],
            text=f"{h} kJ/kg",
            text_font_size="25pt",
            text_color=ENTH_COLOR,
            text_align="right",
            text_baseline="bottom",
            x_offset=-6,
            y_offset=78,
        )
    )

# --- Specific-volume lines (m³/kg dry air) ---
for v in [0.80, 0.84, 0.88, 0.92]:
    t_range = t_db
    w = (v * 101.325 / (0.287055 * (t_range + 273.15)) - 1.0) / 1.6078 * 1000.0
    mask = (w >= 0) & (w <= 30) & (w <= w_sat)
    t_plot, w_plot = t_range[mask], w[mask]
    if t_plot.size < 2:
        continue
    source = ColumnDataSource(
        data={"t": t_plot, "w": w_plot, "family": [f"{v:.2f} m³/kg specific volume"] * len(t_plot)}
    )
    p.line("t", "w", source=source, line_color=SV_COLOR, line_width=3.2, line_alpha=0.9, line_dash="dashdot")
    # Label at the high-humidity end (the saturation curve or the top of the frame),
    # left of the line's start on the empty side
    p.add_layout(
        Label(
            x=t_plot[0],
            y=w_plot[0],
            text=f"{v:.2f} m³/kg",
            text_font_size="25pt",
            text_color=SV_COLOR,
            text_align="left" if v < 0.82 else "right",
            text_baseline="top",
            x_offset=36 if v < 0.82 else -8,
            y_offset=-4 if v < 0.82 else -6,
        )
    )

# --- Comfort zone (20-26 °C, 30-60 % RH) as a filled Band ---
comfort_t = np.linspace(20, 26, 40)
comfort_psat = np.interp(comfort_t, t_db, psat)
pw_lo, pw_hi = 0.30 * comfort_psat, 0.60 * comfort_psat
w_lo = 0.621945 * pw_lo / (P_ATM - pw_lo) * 1000.0
w_hi = 0.621945 * pw_hi / (P_ATM - pw_hi) * 1000.0
comfort_source = ColumnDataSource(data={"t": comfort_t, "w_lo": w_lo, "w_hi": w_hi})
p.add_layout(
    Band(
        base="t",
        lower="w_lo",
        upper="w_hi",
        source=comfort_source,
        fill_color=COMFORT_COLOR,
        fill_alpha=0.18,
        line_color=COMFORT_COLOR,
        line_width=2.5,
        line_alpha=0.7,
    )
)
p.add_layout(
    Label(
        x=23,
        y=w_hi[20] - 1.6,
        text="Comfort Zone",
        text_font_size="22pt",
        text_color=COMFORT_COLOR,
        text_font_style="bold",
        text_align="center",
    )
)

# --- HVAC process path: cooling & dehumidification (state 1 -> state 2) ---
state1_t, state1_rh = 33, 0.55
state2_t, state2_rh = 14, 0.90
ps1 = np.interp(state1_t, t_db, psat)
state1_w = 0.621945 * (state1_rh * ps1) / (P_ATM - state1_rh * ps1) * 1000.0
ps2 = np.interp(state2_t, t_db, psat)
state2_w = 0.621945 * (state2_rh * ps2) / (P_ATM - state2_rh * ps2) * 1000.0

h1 = 1.006 * state1_t + (state1_w / 1000.0) * (2501.0 + 1.86 * state1_t)
h2 = 1.006 * state2_t + (state2_w / 1000.0) * (2501.0 + 1.86 * state2_t)
delta_h = h1 - h2

p.add_layout(
    Arrow(
        end=VeeHead(size=45, fill_color=PROCESS_COLOR, line_color=PROCESS_COLOR),
        x_start=state1_t,
        y_start=state1_w,
        x_end=state2_t,
        y_end=state2_w,
        line_color=PROCESS_COLOR,
        line_width=6.0,
    )
)
state_source = ColumnDataSource(data={"t": [state1_t, state2_t], "w": [state1_w, state2_w]})
p.scatter("t", "w", source=state_source, size=22, fill_color=PROCESS_COLOR, line_color=PAGE_BG, line_width=4)

p.add_layout(
    Label(
        x=state1_t,
        y=state1_w,
        text=f"Outdoor Air\n({state1_t}°C, {int(state1_rh * 100)}% RH)",
        text_font_size="26pt",
        text_color=PROCESS_COLOR,
        text_font_style="bold",
        text_align="left",
        text_baseline="top",
        x_offset=22,
        y_offset=-8,
    )
)
p.add_layout(
    Label(
        x=state2_t,
        y=state2_w,
        text=f"Supply Air ({state2_t}°C, {int(state2_rh * 100)}% RH)",
        text_font_size="26pt",
        text_color=PROCESS_COLOR,
        text_font_style="bold",
        text_align="left",
        text_baseline="top",
        x_offset=24,
        y_offset=-40,
    )
)
p.add_layout(
    Label(
        x=(state1_t + state2_t) / 2,
        y=(state1_w + state2_w) / 2,
        text=f"Cooling & dehumidification\nΔh = {delta_h:.1f} kJ/kg",
        text_font_size="26pt",
        text_color=PROCESS_COLOR,
        text_font_style="italic",
        text_align="left",
        text_baseline="top",
        x_offset=40,
        y_offset=-30,
    )
)

p.add_tools(
    HoverTool(
        tooltips=[("Line", "@family"), ("Dry-bulb", "@t{0.0} °C"), ("Humidity ratio", "@w{0.0} g/kg")],
        line_policy="nearest",
        point_policy="snap_to_data",
    )
)

# --- Style (theme-adaptive chrome + native-pixel sizing) ---
p.title.text_font_size = "50pt"
p.title.text_color = INK
p.title.text_font_style = "bold"
p.title.offset = 6

p.add_layout(
    Title(
        text="Standard atmosphere (101.325 kPa) · ASHRAE psychrometric properties",
        text_font_size="26pt",
        text_color=INK_SOFT,
        text_font_style="italic",
    ),
    "above",
)

p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT
p.xaxis.minor_tick_line_color = None
p.yaxis.minor_tick_line_color = None

p.xgrid.grid_line_color = INK
p.ygrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.12
p.ygrid.grid_line_alpha = 0.12

p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = INK_SOFT

# Save — HTML artifact + headless-Chrome screenshot at the exact canvas size
output_file(f"plot-{THEME}.html", title=title)
save(p)

W, H = 3200, 1800
opts = Options()
for arg in (
    "--headless=new",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    f"--window-size={W},{H}",
    "--hide-scrollbars",
):
    opts.add_argument(arg)
driver = webdriver.Chrome(options=opts)
driver.set_window_size(W, H)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
# Pin the viewport and paint the page in the theme's page color, so the anti-aliased
# canvas edge shows no light line along the top and left of the PNG.
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
# CDP screenshot with an explicit clip: `driver.save_screenshot` only captures the
# visible viewport, which is ~140px shorter than the window in headless Chrome and
# would crop the canvas to 3200x1657. `captureBeyondViewport` grabs the full clip.
shot = driver.execute_cdp_cmd(
    "Page.captureScreenshot",
    {"clip": {"x": 0, "y": 0, "width": W, "height": H, "scale": 1}, "captureBeyondViewport": True},
)
Path(f"plot-{THEME}.png").write_bytes(base64.b64decode(shot["data"]))
driver.quit()
