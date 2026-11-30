""" anyplot.ai
waveform-audio: Audio Waveform Plot
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 87/100 | Updated: 2026-11-30
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import BoxAnnotation, ColumnDataSource, Label, Range1d, Span
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: one position per phase, in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
CHUNK = 8  # samples folded into one min/max pair, so no peak is dropped at this width

# Columns: set these to your table's column names
TIME = "Time (seconds)"  # role: time
AMPLITUDE = "Amplitude"  # role: amplitude
PHASE = "Phase"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("clip.csv")
sample_rate = 22050
duration = 1.5
t = np.linspace(0, duration, int(sample_rate * duration))

# Synthesize audio: fundamental + harmonics with an attack-sustain-release envelope and tremolo
fundamental = 220
signal = (
    0.6 * np.sin(2 * np.pi * fundamental * t)
    + 0.25 * np.sin(2 * np.pi * fundamental * 2 * t)
    + 0.1 * np.sin(2 * np.pi * fundamental * 3 * t)
    + 0.05 * np.sin(2 * np.pi * fundamental * 5 * t)
)
attack_end = 0.05
sustain_end = duration - 0.3
envelope = np.ones(len(t))
envelope[: int(attack_end * sample_rate)] = np.linspace(0, 1, int(attack_end * sample_rate))
envelope[-int(0.3 * sample_rate) :] = np.linspace(1, 0, int(0.3 * sample_rate))
amplitude = signal * envelope * (1.0 - 0.15 * np.sin(2 * np.pi * 5.5 * t))
amplitude = amplitude / np.max(np.abs(amplitude))
phase = np.select([t <= attack_end, t <= sustain_end], ["Attack", "Sustain"], "Release")
df = pd.DataFrame({TIME: t, AMPLITUDE: amplitude, PHASE: phase})

# Plot
# Min/max envelope per chunk of samples, keeping each chunk's phase
n_chunks = len(df) // CHUNK
chunks = df.iloc[: n_chunks * CHUNK]
by_chunk = chunks.groupby(np.arange(len(chunks)) // CHUNK)
env = pd.DataFrame(
    {
        TIME: by_chunk[TIME].mean(),
        PHASE: by_chunk[PHASE].first(),
        "low": by_chunk[AMPLITUDE].min(),
        "high": by_chunk[AMPLITUDE].max(),
    }
)
phases = list(env[PHASE].unique())
bounds = [df[TIME].min()] + [env.loc[env[PHASE] == name, TIME].max() for name in phases[:-1]] + [df[TIME].max()]
y_limit = df[AMPLITUDE].abs().max() * 1.25

title = "waveform-audio · python · bokeh · anyplot.ai"
p = figure(
    width=3200,
    height=1800,
    title=title,
    x_axis_label=TIME,
    y_axis_label=AMPLITUDE,
    y_range=Range1d(-y_limit, y_limit),
    background_fill_color=PAGE_BG,
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
)

# Phase shading, filled min/max envelope and its outline, one color per phase
label_props = {"text_font_size": "34pt", "text_color": INK_MUTED, "text_font_style": "italic", "text_alpha": 1.0}
for i, name in enumerate(phases):
    color = IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]
    left, right = bounds[i], bounds[i + 1]
    src = ColumnDataSource(env[env[PHASE] == name])
    p.add_layout(BoxAnnotation(left=left, right=right, fill_color=color, fill_alpha=0.09))
    p.varea(x=TIME, y1="low", y2="high", source=src, fill_color=color, fill_alpha=0.42)
    for edge in ("low", "high"):
        p.line(TIME, edge, source=src, line_color=color, line_width=2.5, line_alpha=0.8)
    p.add_layout(
        Label(
            x=left if i == 0 else (left + right) / 2,
            y=df[AMPLITUDE].abs().max() * 1.07,
            text=name,
            text_align="left" if i == 0 else "center",
            **label_props,
        )
    )
    if i > 0:
        p.add_layout(
            Span(
                location=left,
                dimension="height",
                line_color=INK_MUTED,
                line_width=2,
                line_dash="dashed",
                line_alpha=0.5,
            )
        )

# Zero baseline
p.add_layout(Span(location=0, dimension="width", line_color=INK_SOFT, line_width=2, line_alpha=0.5))

# Style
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
p.outline_line_color = None
p.border_fill_color = PAGE_BG

p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.15

p.yaxis.ticker = [-1.0, -0.5, 0.0, 0.5, 1.0]

# Save HTML
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot with headless Chrome (Selenium)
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
