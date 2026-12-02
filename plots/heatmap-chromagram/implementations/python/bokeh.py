""" anyplot.ai
heatmap-chromagram: Music Chromagram (Pitch Class Distribution over Time)
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-02
"""

import math
import os
import sys
import time
from itertools import pairwise
from pathlib import Path


# Remove this script's directory from sys.path so 'bokeh.py' doesn't shadow the installed package
_here = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p) != _here]

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import (
    BasicTicker,
    ColorBar,
    ColumnDataSource,
    FixedTicker,
    HoverTool,
    Label,
    LinearColorMapper,
    Range1d,
    Span,
)
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette (the chromagram is single-polarity, so it uses the sequential ramp below)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for fields (colored cells that fill the plot)
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    if not math.isfinite(t):
        return "none"
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# LinearColorMapper takes evenly spaced colors, so sample the stops at 256 even steps
SEQ256 = [ramp_color(SEQ_FIELDS, k / 255) for k in range(256)]

# Columns: set these to your table's column names
TIME = "Time (seconds)"  # role: time
PITCH = "Pitch class"  # role: pitch_class
ENERGY = "Energy"  # role: energy
CHORD = "Chord"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("chromagram.csv")
# Simulated chromagram: 12 pitch classes over 80 time frames, one row per cell
np.random.seed(42)
pitch_classes = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
n_frames = 80
frame_times = np.linspace(0, 8, n_frames)

# Energy matrix simulating the chord progression C major -> G major -> A minor -> F major
energy = np.random.uniform(0.02, 0.12, size=(12, n_frames))

chord_patterns = {
    "C major": {"notes": [0, 4, 7], "boost": [0.9, 0.7, 0.8]},
    "G major": {"notes": [7, 11, 2], "boost": [0.9, 0.7, 0.75]},
    "A minor": {"notes": [9, 0, 4], "boost": [0.85, 0.7, 0.7]},
    "F major": {"notes": [5, 9, 0], "boost": [0.9, 0.7, 0.75]},
}
frames_per_chord = n_frames // len(chord_patterns)

for idx, pattern in enumerate(chord_patterns.values()):
    start = idx * frames_per_chord
    end = start + frames_per_chord
    for note_idx, boost in zip(pattern["notes"], pattern["boost"], strict=True):
        energy[note_idx, start:end] += boost + np.random.uniform(-0.08, 0.08, end - start)
    for note_idx in pattern["notes"]:
        neighbor = (note_idx + 7) % 12
        energy[neighbor, start:end] += 0.15 + np.random.uniform(-0.03, 0.03, end - start)

# Smooth transitions between chords
for i in range(1, len(chord_patterns)):
    boundary = i * frames_per_chord
    for row in range(12):
        window = energy[row, boundary - 2 : boundary + 3]
        energy[row, boundary - 2 : boundary + 3] = np.convolve(window, [0.15, 0.25, 0.3, 0.2, 0.1], mode="same")

energy = np.clip(energy, 0, 1)

df = pd.DataFrame(
    {
        TIME: np.tile(frame_times, 12),
        PITCH: np.repeat(pitch_classes, n_frames),
        ENERGY: np.round(energy.ravel(), 3),
        CHORD: np.tile(np.repeat(list(chord_patterns), frames_per_chord), 12),
    }
)

# Plot: reads only df and the constants above
table = df.pivot_table(index=PITCH, columns=TIME, values=ENERGY, sort=False)
pitches = list(table.index)
times = table.columns.to_numpy(dtype=float)
n_pitch = len(pitches)
dt = float(np.median(np.diff(times)))
t_start, t_end = times.min() - dt / 2, times.max() + dt / 2

# image glyph renders row 0 at bottom; reversing places the first pitch class at top
energy_image = table.to_numpy()[::-1, :]

# One invisible rect per cell carries the hover tooltip
hover_df = df.assign(y=n_pitch - 1 - df[PITCH].map({p: i for i, p in enumerate(pitches)}))
source = ColumnDataSource(hover_df)

mapper = LinearColorMapper(palette=SEQ256, low=0, high=float(df[ENERGY].max()))

# Square canvas (2400×2400) — symmetric pitch×time grid suits 1:1 format
p = figure(
    width=2400,
    height=2400,
    y_range=Range1d(-0.5, n_pitch - 0.5),
    x_range=(t_start, t_end),
    title="heatmap-chromagram · python · bokeh · anyplot.ai",
    x_axis_label=TIME,
    y_axis_label=PITCH,
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=230,
)

# Y-axis: pitch class labels, first one on top
p.yaxis.ticker = FixedTicker(ticks=list(range(n_pitch)))
p.yaxis.major_label_overrides = {i: pitches[n_pitch - 1 - i] for i in range(n_pitch)}

# Seamless heatmap via image glyph — no cell gaps
p.image(image=[energy_image], x=t_start, y=-0.5, dw=t_end - t_start, dh=n_pitch, color_mapper=mapper)

# Invisible rect overlay for HoverTool interactivity
r = p.rect(x=TIME, y="y", width=dt, height=1, source=source, fill_alpha=0, line_alpha=0)

# Chord segments from the data: dashed boundaries between them, a label centred on each
segments = df.groupby(CHORD, sort=False)[TIME].agg(["min", "max"])
for chord, seg in segments.iterrows():
    if seg["min"] > times.min():
        p.add_layout(
            Span(
                location=seg["min"] - dt / 2,
                dimension="height",
                line_color=INK_SOFT,
                line_width=3,
                line_alpha=0.55,
                line_dash="dashed",
            )
        )
    p.add_layout(
        Label(
            x=(seg["min"] + seg["max"]) / 2,
            y=n_pitch - 0.6,
            text=str(chord),
            text_font_size="28pt",
            text_color=INK_SOFT,
            text_align="center",
            text_baseline="top",
            background_fill_color=PAGE_BG,
            background_fill_alpha=0.65,
        )
    )

# Color bar
color_bar = ColorBar(
    color_mapper=mapper,
    width=60,
    ticker=BasicTicker(desired_num_ticks=6),
    label_standoff=15,
    major_label_text_font_size="34pt",
    major_label_text_color=INK_SOFT,
    border_line_color=None,
    padding=20,
    title=ENERGY,
    title_text_font_size="36pt",
    title_text_color=INK,
    title_standoff=20,
    background_fill_color=PAGE_BG,
    bar_line_color=None,
    major_tick_line_color=INK_SOFT,
    minor_tick_line_color=None,
)
p.add_layout(color_bar, "right")

hover = HoverTool(
    tooltips=[(PITCH, f"@{{{PITCH}}}"), (TIME, f"@{{{TIME}}}{{0.00}}"), (ENERGY, f"@{{{ENERGY}}}{{0.000}}")],
    renderers=[r],
)
p.add_tools(hover)

# Font sizes — canonical bokeh values for 2400×2400 canvas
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

# No grid — heatmap fills the entire plot area
p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = None
p.outline_line_color = INK_SOFT

# Theme-adaptive background
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG

# Save interactive HTML (required Bokeh catalog artifact)
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot with headless Chrome — avoid export_png (snap chromium incompatibility)
W, H = 2400, 2400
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
# CDP override ensures exact viewport — window-size alone can drift due to browser chrome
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
