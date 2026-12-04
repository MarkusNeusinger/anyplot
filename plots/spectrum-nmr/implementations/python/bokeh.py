""" anyplot.ai
spectrum-nmr: NMR Spectrum (Nuclear Magnetic Resonance)
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 88/100 | Updated: 2026-12-04
"""

import os
import sys
import time
from pathlib import Path


# bokeh.py is the script name — remove its directory from sys.path so that
# `import bokeh` resolves to the installed package, not this file itself.
_here = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p) != _here]

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, Label, Span
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — single series, first position
BRAND = "#009E73"

# Constants
BASELINE = "baseline"  # group name of every point outside a signal window
SIGNAL_CUTOFF = 0.05  # a point belongs to a signal when it exceeds this share of the group's peak

# Columns: set these to your table's column names
CHEMICAL_SHIFT = "Chemical Shift (ppm)"  # role: chemical_shift
INTENSITY = "Intensity (a.u.)"  # role: intensity
GROUP = "Group"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("spectrum.csv")
# Synthetic 1H NMR spectrum of ethanol (CH3-CH2-OH), Lorentzian lines
np.random.seed(42)
ppm = np.linspace(-0.5, 12.0, 6000)
w = 0.008  # Lorentzian line width
j = 0.07  # J-coupling constant
lines = [  # (center in ppm, relative height, group)
    (0.0, 0.3, "TMS"),
    (1.18 - j, 0.5, "CH₃ (triplet)"),
    (1.18, 1.0, "CH₃ (triplet)"),
    (1.18 + j, 0.5, "CH₃ (triplet)"),
    (2.61, 0.4, "OH (singlet)"),
    (3.69 - 1.5 * j, 0.3, "CH₂ (quartet)"),
    (3.69 - 0.5 * j, 0.9, "CH₂ (quartet)"),
    (3.69 + 0.5 * j, 0.9, "CH₂ (quartet)"),
    (3.69 + 1.5 * j, 0.3, "CH₂ (quartet)"),
]
width = {"TMS": 0.006}
intensity = np.zeros_like(ppm)
for center, height, name in lines:
    wl = width.get(name, w)
    intensity += height * wl**2 / ((ppm - center) ** 2 + wl**2)
intensity += np.random.normal(0, 0.003, len(ppm))
intensity = np.maximum(intensity, 0)
group = np.full(len(ppm), BASELINE, dtype=object)
for center, _, name in lines:
    group[np.abs(ppm - center) < 0.6] = name
df = pd.DataFrame({CHEMICAL_SHIFT: ppm, INTENSITY: intensity, GROUP: group})

# Plot: reads only df and the constants above
source = ColumnDataSource(df)

# Signals: one per named group, located from the data
signals = []
for name in df[GROUP].dropna().unique():
    if str(name) == BASELINE:
        continue
    rows = df[df[GROUP] == name]
    strong = rows[rows[INTENSITY] > SIGNAL_CUTOFF * rows[INTENSITY].max()]
    centroid = np.average(strong[CHEMICAL_SHIFT], weights=strong[INTENSITY])
    signals.append((name, centroid, strong[CHEMICAL_SHIFT].min(), strong[CHEMICAL_SHIFT].max(), rows[INTENSITY].max()))

top = df[INTENSITY].max()
y_end = top * 1.22  # headroom for the two-line labels, no more

# Title with length-scaled fontsize (bokeh default '50pt' baseline at 67 chars)
title_text = "¹H NMR Spectrum of Ethanol · spectrum-nmr · python · bokeh · anyplot.ai"
n = len(title_text)
ratio = 67 / n if n > 67 else 1.0
title_fontsize = f"{max(34, round(50 * ratio))}pt"

# Figure: 3200×1800, reversed x-axis (NMR convention: high ppm on the left)
p = figure(
    width=3200,
    height=1800,
    title=title_text,
    x_axis_label=CHEMICAL_SHIFT,
    y_axis_label=INTENSITY,
    x_range=(df[CHEMICAL_SHIFT].max(), df[CHEMICAL_SHIFT].min()),
    y_range=(-0.02 * top, y_end),
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
)

# Subtle region shading behind each signal
for _, _, left, right, _ in signals:
    pad = 0.15
    p.quad(
        top=y_end,
        bottom=-0.02 * top,
        left=left - pad,
        right=right + pad,
        fill_color=BRAND,
        fill_alpha=0.08,
        line_color=None,
    )

# Filled area under the spectrum
p.varea(x=CHEMICAL_SHIFT, y1=0, y2=INTENSITY, source=source, fill_color=BRAND, fill_alpha=0.12)

# Spectrum line
p.line(x=CHEMICAL_SHIFT, y=INTENSITY, source=source, line_color=BRAND, line_width=2.5)

# TMS reference: dashed vertical line at the reference signal (the lowest shift)
tms_shift = min(signals, key=lambda s: s[1])[1]
p.add_layout(
    Span(
        location=tms_shift, dimension="height", line_color=INK_MUTED, line_width=1.5, line_dash="dashed", line_alpha=0.7
    )
)

# Peak annotations: group name and the measured chemical shift
for name, centroid, _, _, peak in signals:
    p.add_layout(
        Label(
            x=centroid,
            y=peak + 0.04 * top,
            text=f"{name}\n{centroid:.2f} ppm",
            text_font_size="32pt",
            text_color=INK,
            text_font_style="bold",
            text_align="center",
        )
    )

# Hover for the interactive HTML
p.add_tools(
    HoverTool(
        tooltips=[
            (GROUP, f"@{{{GROUP}}}"),
            (CHEMICAL_SHIFT, f"@{{{CHEMICAL_SHIFT}}}{{0.00}}"),
            (INTENSITY, f"@{{{INTENSITY}}}{{0.000}}"),
        ],
        mode="vline",
    )
)

# Theme-adaptive chrome
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None  # L-shaped frame: axes only, no enclosing box

p.title.text_font_size = title_fontsize
p.title.text_color = INK
p.title.text_font_style = "bold"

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

# Grid: y-axis only, very subtle
p.xgrid.grid_line_alpha = 0
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.12

# Save interactive HTML
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot via headless Chrome (export_png is broken on this system)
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
# CDP override pins the inner viewport; --window-size alone leaves phantom browser chrome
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
