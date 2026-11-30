""" anyplot.ai
spectrogram-mel: Mel-Spectrogram for Audio Analysis
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 87/100 | Updated: 2026-11-30
"""

import os
import time
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import BasicTicker, BoxAnnotation, ColorBar, FixedTicker, HoverTool, Label, LinearColorMapper, Span
from bokeh.plotting import figure
from scipy import signal
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for fields (colored cells filling the plot), with its own stops per theme
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# LinearColorMapper takes evenly spaced colors, so sample the stops at 256 even steps
ANYPLOT_SEQ256 = [ramp_color(SEQ_FIELDS, k / 255) for k in range(256)]

# Constants
N_FFT = 2048  # STFT window length (typical value from the spec)
HOP_LENGTH = 512  # samples between STFT frames (typical value from the spec)
TICK_FREQS = [50, 100, 200, 500, 1000, 2000, 4000, 8000]  # Hz labels shown on the mel axis
C4_HZ = 261.63  # reference fundamentals marked as guides
C5_HZ = 523.25
FLOOR_PERCENTILE = 5  # the colour scale starts at this percentile of the dB values

# Columns: set these to your table's column names
AUDIO_SIGNAL = "Audio signal (amplitude)"  # role: audio_signal
SAMPLE_RATE = "Sample rate (Hz)"  # role: sample_rate
N_MELS = "Mel bands"  # role: n_mels

# Data: replace this block with your own table, for example df = pd.read_csv("audio_samples.csv")
# (one row per audio sample; the sample rate and the number of mel bands repeat on every row)
np.random.seed(42)
sample_rate = 22050
duration = 4.0
n_samples = int(sample_rate * duration)
t = np.linspace(0, duration, n_samples, endpoint=False)

# A C-major melody (start s, end s, frequency Hz) with four harmonics per note
notes = [
    (0.0, 1.0, 261.63),  # C4
    (0.5, 1.5, 329.63),  # E4
    (1.0, 2.0, 392.00),  # G4
    (1.5, 2.5, 523.25),  # C5
    (2.0, 3.0, 440.00),  # A4
    (2.5, 3.5, 349.23),  # F4
    (3.0, 4.0, 293.66),  # D4
]

audio_signal = np.zeros(n_samples)
for start, end, freq in notes:
    mask = (t >= start) & (t < end)
    note_len = int(np.sum(mask))
    attack = int(0.05 * sample_rate)
    release = int(0.1 * sample_rate)
    if note_len > attack + release:
        env = np.ones(note_len)
        env[:attack] = np.linspace(0, 1, attack)
        env[-release:] = np.linspace(1, 0, release)
        envelope = np.zeros(n_samples)
        envelope[mask] = env
        audio_signal += envelope * (
            0.6 * np.sin(2 * np.pi * freq * t)
            + 0.25 * np.sin(2 * np.pi * 2 * freq * t)
            + 0.1 * np.sin(2 * np.pi * 3 * freq * t)
            + 0.05 * np.sin(2 * np.pi * 4 * freq * t)
        )

audio_signal += 0.02 * np.random.randn(n_samples)
audio_signal = audio_signal / np.max(np.abs(audio_signal))

df = pd.DataFrame({AUDIO_SIGNAL: audio_signal, SAMPLE_RATE: sample_rate, N_MELS: 128})

# Plot: reads only df and the constants above
sr = int(df[SAMPLE_RATE].iloc[0])
n_mels = int(df[N_MELS].iloc[0])
audio = df[AUDIO_SIGNAL].interpolate(limit_direction="both").to_numpy()  # a missing sample is bridged, not zeroed

# STFT
n_fft = min(N_FFT, len(audio))
hop_length = min(HOP_LENGTH, max(n_fft // 4, 1))
frequencies, times, Zxx = signal.stft(audio, fs=sr, nperseg=n_fft, noverlap=n_fft - hop_length)
power_spectrum = np.abs(Zxx) ** 2

# Mel filterbank from scratch with triangular filters
f_max = sr / 2.0
mel_max = 2595.0 * np.log10(1.0 + f_max / 700.0)
mel_points = np.linspace(0.0, mel_max, n_mels + 2)
hz_points = 700.0 * (10.0 ** (mel_points / 2595.0) - 1.0)
bin_points = np.floor((n_fft + 1) * hz_points / sr).astype(int)

filterbank = np.zeros((n_mels, len(frequencies)))
for m in range(n_mels):
    f_left, f_center, f_right = bin_points[m], bin_points[m + 1], bin_points[m + 2]
    if f_center > f_left:
        rising = np.arange(f_left, f_center)
        filterbank[m, rising] = (rising - f_left) / (f_center - f_left)
    if f_right > f_center:
        falling = np.arange(f_center, f_right)
        filterbank[m, falling] = (f_right - falling) / (f_right - f_center)

mel_spectrogram_db = 10.0 * np.log10(filterbank @ power_spectrum + 1e-10)
vmin = float(np.percentile(mel_spectrogram_db, FLOOR_PERCENTILE))
vmax = float(mel_spectrogram_db.max())

# Y-axis: linear mel band indices with Hz labels at key frequencies
hz_centers = hz_points[1 : n_mels + 1]
tick_bands = []
tick_labels = {}
for f in (f for f in TICK_FREQS if f <= f_max):
    band_idx = int(np.argmin(np.abs(hz_centers - f)))
    tick_bands.append(band_idx)
    tick_labels[band_idx] = f"{f} Hz"

c4_band = int(np.argmin(np.abs(hz_centers - C4_HZ)))
c5_band = int(np.argmin(np.abs(hz_centers - C5_HZ)))

# Frames are columns centred on their time stamps; the image tiles the span between their edges
time_step = times[1] - times[0] if len(times) > 1 else hop_length / sr
time_start = float(times[0] - time_step / 2)
time_end = float(times[-1] + time_step / 2)
time_duration = time_end - time_start
split_time = time_start + 0.625 * time_duration  # where the descending passage begins

title = "spectrogram-mel · python · bokeh · anyplot.ai"
title_fontsize = max(round(50 * 67 / len(title)) if len(title) > 67 else 50, 34)

p = figure(
    width=3200,
    height=1800,
    title=title,
    x_axis_label="Time (seconds)",
    y_axis_label="Frequency (Hz)",
    x_range=(time_start, time_end),
    y_range=(0, n_mels),
    toolbar_location=None,
    tools="",
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
)

# Render mel-spectrogram using Bokeh's native image glyph
color_mapper = LinearColorMapper(palette=ANYPLOT_SEQ256, low=vmin, high=vmax)
p.image(image=[mel_spectrogram_db], x=time_start, y=0, dw=time_duration, dh=n_mels, color_mapper=color_mapper)

# HoverTool for interactive readout in the HTML export
p.add_tools(HoverTool(tooltips=[("Time", "$x{0.000} s"), ("Power", "@image{0.1} dB")]))

# Annotate the rising arpeggio region; ink-coloured text reads on the pale (light) and dark (dark) noise floor
p.add_layout(
    BoxAnnotation(
        left=time_start,
        right=split_time,
        fill_alpha=0,
        line_color=INK,
        line_alpha=0.45,
        line_width=3,
        line_dash="dashed",
    )
)
p.add_layout(
    Label(
        x=time_start + 0.02 * time_duration,
        y=n_mels * 0.85,
        text="C Major Arpeggio (C4 → E4 → G4 → C5)",
        text_font_size="28pt",
        text_color=INK,
        text_font_style="italic",
    )
)
p.add_layout(
    Label(
        x=split_time + 0.02 * time_duration,
        y=n_mels * 0.85,
        text="Descending (A4 → F4 → D4)",
        text_font_size="28pt",
        text_color=INK,
        text_font_style="italic",
    )
)

# Horizontal guides for C4 and C5 fundamentals
for band, name in [(c4_band, "C4"), (c5_band, "C5")]:
    p.add_layout(
        Span(location=band, dimension="width", line_color=INK, line_alpha=0.35, line_width=2, line_dash="dotted")
    )
    p.add_layout(
        Label(
            x=time_end - 0.04 * time_duration,
            y=band + 2,
            text=name,
            text_font_size="26pt",
            text_color=INK,
            text_font_style="bold",
            text_align="right",
        )
    )

# Colorbar
color_bar = ColorBar(
    color_mapper=color_mapper,
    ticker=BasicTicker(desired_num_ticks=8),
    label_standoff=20,
    border_line_color=None,
    location=(0, 0),
    title="Power (dB)",
    title_text_font_size="30pt",
    title_text_font_style="italic",
    title_text_color=INK,
    major_label_text_font_size="28pt",
    major_label_text_color=INK_SOFT,
    background_fill_color=PAGE_BG,
    background_fill_alpha=1.0,
    width=55,
    padding=30,
    title_standoff=20,
)
p.add_layout(color_bar, "right")

# Y-axis Hz labels
p.yaxis.ticker = FixedTicker(ticks=tick_bands)
p.yaxis.major_label_overrides = tick_labels

# Typography
p.title.text_font_size = f"{title_fontsize}pt"
p.title.text_font_style = "bold"
p.title.text_color = INK
p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.axis_label_text_font_style = "normal"
p.yaxis.axis_label_text_font_style = "normal"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT

# Axis chrome
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT
p.xaxis.minor_tick_line_color = None
p.yaxis.minor_tick_line_color = None

# Grid hidden: the image glyph covers the full plot area
p.xgrid.grid_line_alpha = 0.0
p.ygrid.grid_line_alpha = 0.0

p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

# Save HTML (interactive artifact)
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot via headless Chrome; the viewport is pinned through CDP so the PNG is exactly W x H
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
# Paint the page in the theme colour so the anti-aliased canvas edge shows no light line
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
