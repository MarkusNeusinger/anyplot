"""anyplot.ai
bode-basic: Bode Plot for Frequency Response
Library: bokeh 3.10.2 | Python 3.14.11
Quality: pending | Updated: 2027-01-01
"""

import os
import sys


# Prevent self-import: this file is named bokeh.py, which shadows the installed
# bokeh package when its directory sits at the front of sys.path.
_this_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != _this_dir]

import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.layouts import column
from bokeh.models import ColumnDataSource, HoverTool, Label, Span
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]  # Bode curves
PM_COLOR = IMPRINT_PALETTE[1]  # phase margin
GM_COLOR = IMPRINT_PALETTE[4]  # gain margin (semantic red: stability risk)

# Constants
GAIN_REFERENCE_DB = 0  # unity gain
PHASE_REFERENCE_DEG = -180  # phase crossover reference

# Columns: set these to your table's column names
FREQ = "Frequency (Hz)"  # role: frequency_hz
MAG = "Magnitude (dB)"  # role: magnitude_db
PHASE = "Phase (°)"  # role: phase_deg

# Data: replace this block with your own table, for example df = pd.read_csv("response.csv")
# Third-order open-loop transfer function: H(s) = K / (s * (s/w1+1) * (s/w2+1))
K = 100
w1 = 2 * np.pi * 5  # pole at 5 Hz
w2 = 2 * np.pi * 50  # pole at 50 Hz
frequency_hz = np.logspace(-1, 3, 500)
s = 2j * np.pi * frequency_hz
H = K / (s * (s / w1 + 1) * (s / w2 + 1))
df = pd.DataFrame({FREQ: frequency_hz, MAG: 20 * np.log10(np.abs(H)), PHASE: np.degrees(np.unwrap(np.angle(H)))})

# Plot: reads only df and the constants above
freq = df[FREQ].to_numpy()
magnitude_db = df[MAG].to_numpy()
phase_deg = df[PHASE].to_numpy()

log_freq = np.log10(freq)


def crossing_log_freq(values, level):
    """Log-frequency where values first cross level, linearly interpolated between the two bracketing samples."""
    i = int(np.argmax(np.diff(np.sign(values - level)) != 0))
    t = (level - values[i]) / (values[i + 1] - values[i])
    return log_freq[i] + t * (log_freq[i + 1] - log_freq[i])


# Gain crossover: where the magnitude reaches the 0 dB reference
gain_cross_log = crossing_log_freq(magnitude_db, GAIN_REFERENCE_DB)
gain_cross_freq = 10**gain_cross_log
phase_at_gain_cross = np.interp(gain_cross_log, log_freq, phase_deg)
phase_margin = phase_at_gain_cross - PHASE_REFERENCE_DEG

# Phase crossover: where the phase reaches the -180 reference
phase_cross_log = crossing_log_freq(phase_deg, PHASE_REFERENCE_DEG)
phase_cross_freq = 10**phase_cross_log
mag_at_phase_cross = np.interp(phase_cross_log, log_freq, magnitude_db)
gain_margin = GAIN_REFERENCE_DB - mag_at_phase_cross

source = ColumnDataSource(df)
label_x = freq.min() * 1.2

TITLE = "bode-basic · python · bokeh · anyplot.ai"

# Magnitude plot (top panel) — width=3200 height=900, two panels stack to 3200×1800
p_mag = figure(
    width=3200,
    height=900,
    x_axis_type="log",
    x_axis_label="",
    y_axis_label=MAG,
    title=TITLE,
    toolbar_location=None,
    min_border_bottom=30,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
)

mag_line = p_mag.line(FREQ, MAG, source=source, line_width=4, color=BRAND)
p_mag.add_layout(
    Span(
        location=GAIN_REFERENCE_DB,
        dimension="width",
        line_color=INK_SOFT,
        line_width=2,
        line_dash="dashed",
        line_alpha=0.7,
    )
)
p_mag.add_layout(
    Label(
        x=label_x,
        y=GAIN_REFERENCE_DB,
        y_offset=8,
        text="0 dB",
        text_font_size="28pt",
        text_color=INK_SOFT,
        text_font_style="italic",
    )
)
p_mag.scatter([phase_cross_freq], [mag_at_phase_cross], size=18, color=GM_COLOR, marker="circle")
p_mag.scatter([phase_cross_freq], [GAIN_REFERENCE_DB], size=18, color=GM_COLOR, marker="circle")
p_mag.segment(
    x0=[phase_cross_freq],
    y0=[mag_at_phase_cross],
    x1=[phase_cross_freq],
    y1=[GAIN_REFERENCE_DB],
    line_width=3,
    color=GM_COLOR,
    line_dash="dotted",
)
p_mag.add_layout(
    Label(
        x=phase_cross_freq,
        y=GAIN_REFERENCE_DB,
        text=f"GM = {gain_margin:.1f} dB",
        text_font_size="32pt",
        text_font_style="bold",
        text_color=GM_COLOR,
        x_offset=18,
        y_offset=16,
    )
)
p_mag.scatter([gain_cross_freq], [GAIN_REFERENCE_DB], size=18, color=PM_COLOR, marker="circle")
p_mag.add_tools(
    HoverTool(
        tooltips=[("Frequency", f"@{{{FREQ}}}{{0.00}} Hz"), ("Magnitude", f"@{{{MAG}}}{{0.0}} dB")],
        renderers=[mag_line],
        mode="vline",
        line_policy="nearest",
    )
)

# Phase plot (bottom panel)
p_phase = figure(
    width=3200,
    height=900,
    x_axis_type="log",
    x_axis_label=FREQ,
    y_axis_label=PHASE,
    x_range=p_mag.x_range,
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=30,
    min_border_right=50,
)

phase_line = p_phase.line(FREQ, PHASE, source=source, line_width=4, color=BRAND)
p_phase.add_layout(
    Span(
        location=PHASE_REFERENCE_DEG,
        dimension="width",
        line_color=INK_SOFT,
        line_width=2,
        line_dash="dashed",
        line_alpha=0.7,
    )
)
p_phase.add_layout(
    Label(
        x=label_x,
        y=PHASE_REFERENCE_DEG,
        y_offset=8,
        text=f"{PHASE_REFERENCE_DEG}°",
        text_font_size="28pt",
        text_color=INK_SOFT,
        text_font_style="italic",
    )
)
p_phase.scatter([gain_cross_freq], [phase_at_gain_cross], size=18, color=PM_COLOR, marker="circle")
p_phase.scatter([gain_cross_freq], [PHASE_REFERENCE_DEG], size=18, color=PM_COLOR, marker="circle")
p_phase.segment(
    x0=[gain_cross_freq],
    y0=[phase_at_gain_cross],
    x1=[gain_cross_freq],
    y1=[PHASE_REFERENCE_DEG],
    line_width=3,
    color=PM_COLOR,
    line_dash="dotted",
)
p_phase.add_layout(
    Label(
        x=gain_cross_freq,
        y=PHASE_REFERENCE_DEG,
        text=f"PM = {phase_margin:.1f}°",
        text_font_size="32pt",
        text_font_style="bold",
        text_color=PM_COLOR,
        text_align="right",
        x_offset=-18,
        y_offset=-62,
    )
)
p_phase.scatter([phase_cross_freq], [PHASE_REFERENCE_DEG], size=18, color=GM_COLOR, marker="circle")
p_phase.add_tools(
    HoverTool(
        tooltips=[("Frequency", f"@{{{FREQ}}}{{0.00}} Hz"), ("Phase", f"@{{{PHASE}}}{{0.0}}°")],
        renderers=[phase_line],
        mode="vline",
        line_policy="nearest",
    )
)

# Style — shared chrome for both panels
p_mag.title.text_color = INK
p_mag.title.text_font_size = "50pt"
p_mag.title.text_font_style = "normal"
for p in (p_mag, p_phase):
    p.background_fill_color = PAGE_BG
    p.border_fill_color = PAGE_BG
    p.outline_line_color = None
    p.xaxis.axis_label_text_color = INK
    p.yaxis.axis_label_text_color = INK
    p.xaxis.axis_label_text_font_style = "normal"
    p.yaxis.axis_label_text_font_style = "normal"
    p.xaxis.major_label_text_color = INK_SOFT
    p.yaxis.major_label_text_color = INK_SOFT
    p.xaxis.axis_line_color = INK_SOFT
    p.yaxis.axis_line_color = INK_SOFT
    p.xaxis.major_tick_line_color = INK_SOFT
    p.yaxis.major_tick_line_color = INK_SOFT
    p.xaxis.minor_tick_line_color = None
    p.yaxis.minor_tick_line_color = None
    p.xaxis.axis_label_text_font_size = "42pt"
    p.yaxis.axis_label_text_font_size = "42pt"
    p.xaxis.major_label_text_font_size = "34pt"
    p.yaxis.major_label_text_font_size = "34pt"
    p.xgrid.grid_line_alpha = 0.15
    p.ygrid.grid_line_alpha = 0.15
    p.xgrid.grid_line_color = INK
    p.ygrid.grid_line_color = INK

# Layout — two 900px panels stacked to 3200×1800 total
layout = column(p_mag, p_phase, spacing=0)

# Save interactive HTML catalog artifact
output_file(f"plot-{THEME}.html")
save(layout)

# Screenshot with headless Chrome — CDP setDeviceMetricsOverride forces exact
# inner viewport (--window-size alone is consumed by browser chrome in headless).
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
