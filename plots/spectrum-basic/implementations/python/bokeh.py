""" anyplot.ai
spectrum-basic: Frequency Spectrum Plot
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 87/100 | Updated: 2026-12-26
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, LabelSet, Range1d
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
N_PEAKS = 5  # the dominant components that get a frequency label above the tip
TITLE = "1 kHz Test Tone · spectrum-basic · python · bokeh · anyplot.ai"

# Columns: set these to your table's column names
FREQUENCY = "Frequency (Hz)"  # role: frequency
LEVEL = "Level (dBFS)"  # role: amplitude

# Data: replace this block with your own table, for example df = pd.read_csv("spectrum.csv")
# Invented averaged measurement of an audio interface playing a 1 kHz test tone at -1 dBFS
rng = np.random.default_rng(42)
freqs = np.arange(20, 20001, 5.0)  # one bin every 5 Hz
floor_db = -145.0  # averaged noise floor
tones = {1000: -1.0, 2000: -105.0, 3000: -105.0, 50: -115.0, 150: -115.0}  # Hz: dBFS (tone, harmonics, mains hum)
power = 10 ** ((floor_db + rng.normal(0, 0.6, freqs.size)) / 10)  # averaging leaves a small ripple
for tone_hz, tone_db in tones.items():
    center = np.searchsorted(freqs, tone_hz)
    for shift, leak in ((0, 1.0), (-1, 0.25), (1, 0.25), (-2, 0.004), (2, 0.004)):  # window leakage into the neighbours
        power[center + shift] += leak * 10 ** (tone_db / 10)
df = pd.DataFrame({FREQUENCY: freqs, LEVEL: 10 * np.log10(power)})

# Plot: reads only df and the constants above
freq = df[FREQUENCY].to_numpy()
level = df[LEVEL].to_numpy()
span = level.max() - level.min()
floor = level.min() - 0.03 * span
ceiling = level.max() + 0.07 * span  # headroom for the label above the tallest peak

# Dominant components: the highest local maxima of the spectrum
is_peak = np.r_[False, (level[1:-1] > level[:-2]) & (level[1:-1] > level[2:]), False]
peak_idx = np.flatnonzero(is_peak)
peak_idx = np.sort(peak_idx[np.argsort(level[peak_idx])[::-1][:N_PEAKS]])
peaks = ColumnDataSource(
    {
        "x": freq[peak_idx],
        "y": level[peak_idx],
        "text": [f"{f:g} Hz" if f < 1000 else f"{f / 1000:g} kHz" for f in freq[peak_idx]],
    }
)

source = ColumnDataSource(df)

p = figure(
    width=3200,
    height=1800,
    title=TITLE,
    x_axis_label=FREQUENCY,
    y_axis_label=LEVEL,
    x_axis_type="log",
    y_range=Range1d(floor, ceiling),
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=60,
)

p.varea(x=FREQUENCY, y1=LEVEL, y2=floor, source=source, fill_color=IMPRINT_PALETTE[0], fill_alpha=0.15)
line = p.line(x=FREQUENCY, y=LEVEL, source=source, line_width=4, line_color=IMPRINT_PALETTE[0])

p.add_layout(
    LabelSet(
        x="x",
        y="y",
        text="text",
        source=peaks,
        text_align="center",
        text_baseline="bottom",
        y_offset=22,
        text_font_size="30pt",
        text_color=INK,
    )
)

# One hover box with frequency and level, text as large as the tick labels
hover_style = f"font-size:34pt; color:{INK}; background:{ELEVATED_BG}; padding:10px 16px; border:2px solid {INK_SOFT}; white-space:nowrap"
hover = HoverTool(
    renderers=[line],
    mode="vline",
    tooltips=(
        f'<div style="{hover_style}"><div>@{{{FREQUENCY}}}{{0,0}} Hz</div><div>@{{{LEVEL}}}{{0.0}} dBFS</div></div>'
    ),
    formatters={f"@{{{FREQUENCY}}}": "numeral", f"@{{{LEVEL}}}": "numeral"},
)
p.add_tools(hover)

# Style
p.title.text_font_size = "50pt"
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
p.xaxis.minor_tick_line_color = INK_SOFT
p.xgrid.grid_line_color = INK
p.ygrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.10
p.ygrid.grid_line_alpha = 0.10

p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = INK_SOFT

# Save the interactive HTML
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot with headless Chrome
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
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
