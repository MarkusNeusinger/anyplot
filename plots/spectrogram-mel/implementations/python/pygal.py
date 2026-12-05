""" anyplot.ai
spectrogram-mel: Mel-Spectrogram for Audio Analysis
Library: pygal 3.1.3 | Python 3.14.10
Quality: 86/100 | Updated: 2026-12-05
"""

import math
import os
from itertools import pairwise

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style
from scipy import signal


# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Imprint sequential ramp for colored cells that fill the plot, with its own stops per theme
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
NOTE_LETTERS = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
N_FFT = 2048
HOP_LENGTH = 512
DB_FLOOR = -80.0  # dB below the loudest cell that the color scale reaches
MAX_FRAMES = 240  # frames pygal draws as columns; longer audio is pooled by its loudest frame
MAX_ROWS = 128  # mel bands pygal draws as rows; more bands are pooled by their loudest band
DB_KEY_STEP = 10.0  # dB between the entries of the color key


def note_name(freq_hz):
    """The equal-tempered note nearest freq_hz (A4 = 440 Hz), such as "C4"."""
    semitone = round(12 * math.log2(freq_hz / 440.0)) + 57  # semitones above C0
    return f"{NOTE_LETTERS[semitone % 12]}{semitone // 12}"


def hz_to_mel(freq_hz):
    """The mel value of a frequency (HTK formula)."""
    return 2595.0 * np.log10(1.0 + np.asarray(freq_hz, dtype=float) / 700.0)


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


# Columns: set these to your table's column names
AMPLITUDE = "Amplitude"  # role: audio_signal
SAMPLE_RATE = "Sample rate (Hz)"  # role: sample_rate
N_MELS = "Mel bands"  # role: n_mels
PITCH = "Note pitch (Hz)"  # role: extra

# Data: replace this block with your own recording, for example df = pd.read_csv("audio.csv"),
# one row per audio sample with the sample rate and the mel band count repeated on every row
np.random.seed(42)

sample_rate = 22050
duration = 3.0
t = np.linspace(0, duration, int(sample_rate * duration), endpoint=False)

# C-major arpeggio: C4 → E4 → G4 → C5 → G4 → E4 (ascending then descending)
note_freqs = [261.6, 329.6, 392.0, 523.3, 392.0, 329.6]
note_duration = duration / len(note_freqs)
audio_signal = np.zeros_like(t)
pitch = np.zeros_like(t)

for idx, freq in enumerate(note_freqs):
    start = int(idx * note_duration * sample_rate)
    end = int((idx + 1) * note_duration * sample_rate)
    note_t = t[start:end] - t[start]
    envelope = np.exp(-2.0 * note_t / note_duration)
    audio_signal[start:end] += envelope * np.sin(2 * np.pi * freq * note_t)
    audio_signal[start:end] += 0.5 * envelope * np.sin(2 * np.pi * 2 * freq * note_t)
    audio_signal[start:end] += 0.25 * envelope * np.sin(2 * np.pi * 3 * freq * note_t)
    pitch[start:end] = freq

audio_signal += 0.02 * np.random.randn(len(t))

df = pd.DataFrame({AMPLITUDE: audio_signal, SAMPLE_RATE: sample_rate, N_MELS: 128, PITCH: pitch})

# Plot: the mel spectrogram and the note annotations are computed from df
audio = df[AMPLITUDE].to_numpy(dtype=float)
audio = np.nan_to_num(audio - np.nanmean(audio))  # a missing sample is silence in the STFT
rate = float(df[SAMPLE_RATE].iloc[0])
# More mel bands than FFT bins would leave empty filters, so the bin count caps the band count
n_mels = min(int(df[N_MELS].iloc[0]), N_FFT // 2 + 1)

# Triangular mel filterbank from 0 Hz to Nyquist (no librosa dependency)
mel_max = float(hz_to_mel(rate / 2.0))
hz_points = 700.0 * (10.0 ** (np.linspace(0.0, mel_max, n_mels + 2) / 2595.0) - 1.0)
fft_freqs = np.linspace(0.0, rate / 2.0, N_FFT // 2 + 1)
lower, center, upper = hz_points[:-2, None], hz_points[1:-1, None], hz_points[2:, None]
mel_filters = np.maximum(
    0.0, np.minimum((fft_freqs - lower) / (center - lower), (upper - fft_freqs) / (upper - center))
)

# STFT → mel power → dB relative to the loudest cell, clipped at the floor
_, frame_times, stft = signal.stft(audio, fs=rate, nperseg=N_FFT, noverlap=N_FFT - HOP_LENGTH)
mel_db = 10 * np.log10(mel_filters @ np.abs(stft) ** 2 + 1e-10)
mel_db = np.maximum(mel_db - mel_db.max(), DB_FLOOR)

# Long recordings: pool runs of frames by their loudest value, so no onset or peak is lost
pool = max(1, math.ceil(len(frame_times) / MAX_FRAMES))
n_cols = math.ceil(len(frame_times) / pool)
padded = np.pad(mel_db, ((0, 0), (0, n_cols * pool - len(frame_times))), constant_values=DB_FLOOR)
mel_db = padded.reshape(n_mels, n_cols, pool).max(axis=2)
frame_step = pool * HOP_LENGTH / rate
col_start = frame_times[::pool] - HOP_LENGTH / rate / 2
col_end = col_start + frame_step

# Many mel bands: pool runs of neighbouring bands by their loudest value, the same way
band_pool = max(1, math.ceil(n_mels / MAX_ROWS))
n_rows = math.ceil(n_mels / band_pool)
padded = np.pad(mel_db, ((0, n_rows * band_pool - n_mels), (0, 0)), constant_values=DB_FLOOR)
mel_db = padded.reshape(n_rows, band_pool, n_cols).max(axis=1)
row_hz = hz_points[1:-1][::band_pool]

# Note onsets: one at each change of pitch, named by the nearest equal-tempered note and pinned to
# the cell of its fundamental just after the onset
pitch_hz = df[PITCH].to_numpy(dtype=float)
onsets = np.flatnonzero(np.r_[True, pitch_hz[1:] != pitch_hz[:-1]])
note_ends = np.r_[onsets[1:], len(pitch_hz)]
note_cells = {}
for a, b in zip(onsets, note_ends, strict=True):
    if not (np.isfinite(pitch_hz[a]) and 0 < pitch_hz[a] < rate / 2):
        continue
    col = int(np.searchsorted(col_start, (a + 0.08 * (b - a)) / rate, side="right")) - 1
    row = int(np.argmin(np.abs(row_hz - pitch_hz[a])))
    note_cells[(row, max(col, 0))] = note_name(pitch_hz[a])

# Color key: the legend shows the ramp in steps of DB_KEY_STEP, loudest first
key_db = np.arange(0.0, DB_FLOOR - DB_KEY_STEP / 2, -DB_KEY_STEP)
key_colors = [ramp_color(SEQ_FIELDS, (db - DB_FLOOR) / -DB_FLOOR) for db in key_db]

# Plot style with theme-adaptive chrome; every cell carries its own ramp color, and the series
# colors only paint the legend's key swatches
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=(*key_colors, *IMPRINT_PALETTE),
    value_colors=(INK,) * (len(key_db) + n_rows),
    opacity="1",
    opacity_hover="0.8",
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=46,
    tooltip_font_size=36,
    font_family="sans-serif",
    stroke_width=0,
)

# Mel-warped y axis: row i fills i..i+1, Hz labels sit at their mel position
tick_hz = [f for f in (100, 200, 500, 1000, 2000, 4000, 8000, 16000) if f < rate / 2]
y_labels = [
    {"value": float(hz_to_mel(f)) / mel_max * n_rows, "label": f"{f / 1000:g}k" if f >= 1000 else f"{f}"}
    for f in tick_hz
]

chart = pygal.Histogram(
    width=3200,
    height=1800,
    style=custom_style,
    title="spectrogram-mel · python · pygal · anyplot.ai",
    x_title="Time (s)",
    y_title="Frequency (Hz, mel scale)",
    legend_at_bottom=False,
    legend_box_size=44,
    css=["file://style.css", "file://graph.css", "inline:.text-overlay text.value { font-weight: bold; }"],
    print_values=True,
    print_values_position="top",
    show_x_guides=False,
    show_y_guides=False,
    range=(0, n_rows),
    y_labels=y_labels,
    x_value_formatter=lambda x: f"{x:.1f}",
    margin_top=50,
    margin_bottom=60,
    margin_left=50,
    margin_right=60,
    spacing=24,
    tooltip_border_radius=6,
)

# The legend is the color key: one swatch per DB_KEY_STEP, in the ramp's color for that level
for db in key_db:
    chart.add(f"{db:.0f} dB", [])

# pygal draws every cell: one series per mel row, from the top row down, each bar reaching up to
# its row so the next row paints over the part below it — the visible strip is the row itself.
# A cell prints its note name above it when a note starts there; the tooltip reads its level.
for row in range(n_rows - 1, -1, -1):
    cells = [
        {
            "value": (row + 1, float(x0), float(x1)),
            "color": ramp_color(SEQ_FIELDS, (db - DB_FLOOR) / -DB_FLOOR),
            "label": f"{row_hz[row]:.0f} Hz · {x0:.2f} s · {db:.0f} dB",
            "formatter": lambda _, name=note_cells.get((row, col), ""): name,
        }
        for col, (db, x0, x1) in enumerate(zip(mel_db[row], col_start, col_end, strict=True))
    ]
    chart.add(None, cells)

# Save PNG + HTML (pygal is interactive)
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
