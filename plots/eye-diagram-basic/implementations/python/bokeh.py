""" anyplot.ai
eye-diagram-basic: Signal Integrity Eye Diagram
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 82/100 | Updated: 2026-12-01
"""

import os
import time
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColorBar, Label, LinearColorMapper, NumeralTickFormatter
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (Imprint palette — theme-adaptive chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BRAND = "#009E73"  # Imprint palette position 1 — first series / eye-opening highlight

# Imprint sequential ramp for the density field (colored cells fill the plot)
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


ANYPLOT_SEQ256 = [ramp_color(SEQ_FIELDS, k / 255) for k in range(256)]

# Constants
SAMPLES_PER_UI = 150
N_BITS = 3
N_TRACES = 400
NOISE_SIGMA = 0.05
JITTER_SIGMA = 0.03

TIME = "Time (UI)"  # role: time
VOLTAGE = "Voltage (V)"  # role: voltage
TRACE_ID = "trace_id"  # role: trace_id

# Data
# Simulated NRZ signal, folded into a 2-UI window
rng = np.random.default_rng(42)
rows = []
for trace in range(N_TRACES):
    bits = rng.integers(0, 2, N_BITS + 1)
    signal = np.zeros(N_BITS * SAMPLES_PER_UI)
    t_local = np.linspace(0, 1, SAMPLES_PER_UI)
    for i in range(N_BITS):
        jitter = rng.normal(0, JITTER_SIGMA)
        if bits[i] != bits[i + 1]:
            edge = 1 / (1 + np.exp(-12 * (t_local - jitter)))  # band-limited sigmoid edge
            signal[i * SAMPLES_PER_UI : (i + 1) * SAMPLES_PER_UI] = edge if bits[i + 1] > bits[i] else 1 - edge
        else:
            signal[i * SAMPLES_PER_UI : (i + 1) * SAMPLES_PER_UI] = float(bits[i + 1])
    signal += rng.normal(0, NOISE_SIGMA, signal.size)
    start = SAMPLES_PER_UI // 2
    window = signal[start : start + 2 * SAMPLES_PER_UI]
    rows.append(pd.DataFrame({TRACE_ID: trace, TIME: np.linspace(0, 2, window.size), VOLTAGE: window}))
df = pd.concat(rows, ignore_index=True)

# Plot
# Density histogram: time and voltage bins span the data; log scale for contrast
time_edges = np.linspace(df[TIME].min(), df[TIME].max(), df[TIME].nunique() // 2 + 1)
v_pad = 0.1 * (df[VOLTAGE].max() - df[VOLTAGE].min())
voltage_edges = np.linspace(df[VOLTAGE].min() - v_pad, df[VOLTAGE].max() + v_pad, 261)
time_bins = len(time_edges) - 1
voltage_bins = len(voltage_edges) - 1
histogram, _, _ = np.histogram2d(df[TIME], df[VOLTAGE], bins=[time_edges, voltage_edges])
histogram = np.log1p(histogram).T
histogram = np.where(histogram > 0, histogram, np.nan)  # empty bins show the page

# Measure eye opening from the density data
voltage_centers = 0.5 * (voltage_edges[:-1] + voltage_edges[1:])
time_centers = 0.5 * (time_edges[:-1] + time_edges[1:])

# Eye height: vertical slice at center UI
center_col = time_bins // 2
center_slice = np.where(np.isnan(histogram[:, center_col]), 0.0, histogram[:, center_col])
threshold = 0.3 * center_slice.max()

mid_idx = voltage_bins // 2
low_indices = np.where(center_slice < threshold)[0]
eye_region = low_indices[(low_indices >= mid_idx - voltage_bins // 4) & (low_indices <= mid_idx + voltage_bins // 4)]
lower_eye = voltage_centers[eye_region[0]] if len(eye_region) > 0 else voltage_centers[mid_idx - 10]
upper_eye = voltage_centers[eye_region[-1]] if len(eye_region) > 0 else voltage_centers[mid_idx + 10]
eye_height = upper_eye - lower_eye

# Eye width: horizontal slice at the eye's mid voltage
mid_v_idx = np.searchsorted(voltage_centers, (lower_eye + upper_eye) / 2)
mid_slice = np.where(np.isnan(histogram[mid_v_idx, :]), 0.0, histogram[mid_v_idx, :])
low_time_indices = np.where(mid_slice < threshold)[0]
center_time_idx = time_bins // 2
eye_time_region = low_time_indices[
    (low_time_indices >= center_time_idx - time_bins // 4) & (low_time_indices <= center_time_idx + time_bins // 4)
]
eye_left = time_centers[eye_time_region[0]] if len(eye_time_region) > 0 else time_centers[center_time_idx - 20]
eye_right = time_centers[eye_time_region[-1]] if len(eye_time_region) > 0 else time_centers[center_time_idx + 20]
eye_width = eye_right - eye_left
eye_mid_v = (upper_eye + lower_eye) / 2
eye_mid_t = (time_edges[0] + time_edges[-1]) / 2

TITLE = "eye-diagram-basic · python · bokeh · anyplot.ai"
p = figure(
    width=3200,
    height=1800,
    title=TITLE,
    x_axis_label=TIME,
    y_axis_label=VOLTAGE,
    x_range=(time_edges[0], time_edges[-1]),
    y_range=(voltage_edges[0], voltage_edges[-1]),
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=80,
)

color_mapper = LinearColorMapper(
    palette=ANYPLOT_SEQ256, low=float(np.nanmin(histogram)), high=float(np.nanmax(histogram)), nan_color=PAGE_BG
)

p.image(
    image=[histogram],
    x=time_edges[0],
    y=voltage_edges[0],
    dw=time_edges[-1] - time_edges[0],
    dh=voltage_edges[-1] - voltage_edges[0],
    color_mapper=color_mapper,
)

# Eye height annotation — vertical line with end caps
cap_w = 0.018
p.line(x=[eye_mid_t, eye_mid_t], y=[lower_eye, upper_eye], line_color=BRAND, line_width=3, line_alpha=0.9)
for cap_y in [lower_eye, upper_eye]:
    p.line(x=[eye_mid_t - cap_w, eye_mid_t + cap_w], y=[cap_y, cap_y], line_color=BRAND, line_width=3, line_alpha=0.9)

# Eye width annotation — horizontal line with end caps
cap_h = 0.018
p.line(x=[eye_left, eye_right], y=[eye_mid_v, eye_mid_v], line_color=BRAND, line_width=3, line_alpha=0.9)
for cap_x in [eye_left, eye_right]:
    p.line(x=[cap_x, cap_x], y=[eye_mid_v - cap_h, eye_mid_v + cap_h], line_color=BRAND, line_width=3, line_alpha=0.9)

# Eye measurement labels
p.add_layout(
    Label(
        x=eye_mid_t + 0.04,
        y=eye_mid_v + 0.2,
        text=f"Eye Height: {eye_height:.2f} V",
        text_color=BRAND,
        text_font_size="26pt",
        text_font_style="bold",
        background_fill_color=ELEVATED_BG,
        background_fill_alpha=0.90,
    )
)
p.add_layout(
    Label(
        x=(eye_left + eye_right) / 2,
        y=eye_mid_v - 0.12,
        text=f"Eye Width: {eye_width:.2f} UI",
        text_color=BRAND,
        text_font_size="26pt",
        text_font_style="bold",
        text_align="center",
        background_fill_color=ELEVATED_BG,
        background_fill_alpha=0.90,
    )
)

# ColorBar
color_bar = ColorBar(
    color_mapper=color_mapper,
    title="Log Density",
    title_text_font_size="30pt",
    title_text_color=INK,
    title_standoff=26,
    label_standoff=20,
    width=70,
    location=(0, 0),
    major_label_text_font_size="26pt",
    major_label_text_color=INK_SOFT,
    padding=50,
    background_fill_color=PAGE_BG,
    bar_line_color=INK_SOFT,
)
p.add_layout(color_bar, "right")

# Style — sizes per bokeh.md for 3200×1800 canvas
p.title.text_font_size = "50pt"
p.title.text_font_style = "normal"
p.title.text_color = INK
p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT
p.xaxis.minor_tick_line_color = None
p.yaxis.minor_tick_line_color = None
p.xaxis.formatter = NumeralTickFormatter(format="0.0")
p.yaxis.formatter = NumeralTickFormatter(format="0.0")

# Remove grid lines for clean heatmap aesthetic
p.xgrid.grid_line_alpha = 0
p.ygrid.grid_line_alpha = 0

# Theme-adaptive chrome
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = INK_SOFT

# Save interactive HTML
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot with headless Chrome — Selenium 4 + CDP viewport override for exact dimensions
W, H = 3200, 1800
opts = Options()
for arg in (
    "--headless=new",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    "--hide-scrollbars",
    "--force-device-scale-factor=1",
):
    opts.add_argument(arg)
driver = webdriver.Chrome(options=opts)
# CDP override sets the viewport (content area) to exactly W×H, bypassing
# the ~143 px browser-chrome height that --window-size includes.
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
# Paint the page in the theme color so the anti-aliased canvas edge shows no white line
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
