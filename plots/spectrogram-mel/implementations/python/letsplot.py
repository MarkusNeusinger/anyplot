""" anyplot.ai
spectrogram-mel: Mel-Spectrogram for Audio Analysis
Library: letsplot 4.11.0 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-03
"""

import math
import os
from itertools import pairwise

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_label,
    geom_tile,
    ggplot,
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
    scale_fill_gradientn,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)


LetsPlot.setup_html()

# Theme tokens: Imprint palette + theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp for fields (colored cells that fill the plot), as (position, hex) stops
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
N_FFT = 2048
HOP_LENGTH = 512
N_MELS = 128  # filter-bank size, the spec's n_mels
DB_RANGE = 60.0  # dB below the loudest cell that the color scale keeps
FREQ_MAX = 4000  # Hz, upper edge of the displayed band
LABEL_HZ = [100, 200, 500, 1000, 2000, 4000]  # Hz labels on the mel axis
NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def hz_to_mel(hz):
    return 2595 * np.log10(1 + np.asarray(hz) / 700)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Columns: set these to your table's column names
TIME = "Time (s)"  # role: extra
AUDIO_SIGNAL = "Amplitude"  # role: audio_signal
SAMPLE_RATE = "Sample rate (Hz)"  # role: sample_rate
MEL_BANDS = "Mel bands"  # role: n_mels

# Data: replace this block with your own table, for example df = pd.read_csv("audio.csv")
# one row per audio sample (mono); the sampling rate is read from the time column
np.random.seed(42)
sample_rate = 22050
duration = 3.0
n_samples = int(sample_rate * duration)
t = np.linspace(0, duration, n_samples, endpoint=False)

# C major arpeggio (C4, E4, G4, C5) with four harmonics and vibrato
melody_freqs = [261.6, 329.6, 392.0, 523.3]
audio = np.zeros(n_samples)
for i, freq in enumerate(melody_freqs):
    start = int(i * n_samples / len(melody_freqs))
    end = int((i + 1) * n_samples / len(melody_freqs))
    segment_t = t[start:end]
    envelope = np.sin(np.linspace(0, np.pi, end - start)) ** 1.5
    vibrato = 0.8 * np.sin(2 * np.pi * 5.5 * segment_t)  # phase modulation: a few Hz of pitch wobble
    audio[start:end] += 0.5 * envelope * np.sin(2 * np.pi * freq * segment_t + vibrato)
    for harmonic, amplitude in [(2, 0.25), (3, 0.15), (4, 0.08), (5, 0.05)]:
        audio[start:end] += (
            (amplitude / harmonic) * envelope * np.sin(2 * np.pi * freq * harmonic * segment_t + harmonic * vibrato)
        )
audio += 0.015 * np.random.randn(n_samples)

df = pd.DataFrame({TIME: t, AUDIO_SIGNAL: audio})

# Plot: reads only df and the constants above
signal = df[AUDIO_SIGNAL].to_numpy()
fs = round(1 / np.nanmedian(np.diff(df[TIME].to_numpy())))  # sampling rate from the time column

# Short-time power spectrum, one column per frame
window = np.hanning(N_FFT)
frames = np.lib.stride_tricks.sliding_window_view(signal, N_FFT)[::HOP_LENGTH]
stft_power = np.abs(np.fft.rfft(frames * window, axis=1)).T ** 2
frame_times = np.arange(frames.shape[0]) * HOP_LENGTH / fs
fft_freqs = np.fft.rfftfreq(N_FFT, 1.0 / fs)

# Mel filter bank
mel_low, mel_high = hz_to_mel(0), hz_to_mel(fs / 2)
mel_edges = np.linspace(mel_low, mel_high, N_MELS + 2)
hz_edges = 700 * (10 ** (mel_edges / 2595) - 1)
fft_bins = np.floor((N_FFT + 1) * hz_edges / fs).astype(int)

mel_filterbank = np.zeros((N_MELS, len(fft_freqs)))
for m in range(1, N_MELS + 1):
    f_left, f_center, f_right = fft_bins[m - 1], fft_bins[m], fft_bins[m + 1]
    for k in range(f_left, min(f_center, len(fft_freqs))):
        if f_center != f_left:
            mel_filterbank[m - 1, k] = (k - f_left) / (f_center - f_left)
    for k in range(f_center, min(f_right, len(fft_freqs))):
        if f_right != f_center:
            mel_filterbank[m - 1, k] = (f_right - k) / (f_right - f_center)

mel_db = 10 * np.log10(mel_filterbank @ stft_power + 1e-10)
db_max = round(float(np.nanmax(mel_db)), 1)
db_min = db_max - DB_RANGE
mel_db = np.clip(mel_db, db_min, db_max)

# Tidy tile table: one row per (frame, mel band), bands up to FREQ_MAX
band_hz = hz_edges[1:-1]
shown = np.flatnonzero(band_hz <= FREQ_MAX)
frame_grid, band_grid = np.meshgrid(frame_times, shown)
TILE_TIME, TILE_BAND, TILE_DB, TILE_HZ, TILE_NOTE = "time", "band", "power", "hz", "note"
tiles = pd.DataFrame(
    {
        TILE_TIME: frame_grid.ravel(),
        TILE_BAND: band_grid.ravel(),
        TILE_DB: mel_db[shown].ravel(),
        TILE_HZ: band_hz[band_grid.ravel()],
    }
)

# Y axis: Hz labels placed at their mel band index
label_pos = np.interp(hz_to_mel(LABEL_HZ), np.linspace(mel_low, mel_high, N_MELS), np.arange(N_MELS))
label_text = [f"{hz // 1000}k" if hz >= 1000 else str(hz) for hz in LABEL_HZ]

# Note labels: each run of loud frames is one note, named from its median spectral peak
loud = np.nanmax(mel_db, axis=0) > db_max - DB_RANGE / 2
run_id = np.cumsum(np.diff(loud.astype(int), prepend=0) == 1)
note_rows = []
for run in range(1, run_id.max() + 1 if loud.any() else 1):
    cols = np.flatnonzero(loud & (run_id == run))
    if len(cols) < 5:
        continue
    peak_hz = np.median(fft_freqs[np.argmax(stft_power[:, cols], axis=0)])
    if peak_hz <= 0:
        continue
    midi = round(69 + 12 * math.log2(peak_hz / 440))
    note_rows.append(
        {
            TILE_TIME: frame_times[cols].mean(),
            TILE_BAND: np.interp(hz_to_mel(peak_hz), np.linspace(mel_low, mel_high, N_MELS), np.arange(N_MELS)),
            TILE_NOTE: f"{NOTE_NAMES[midi % 12]}{midi // 12 - 1}",
        }
    )
notes = pd.DataFrame(note_rows, columns=[TILE_TIME, TILE_BAND, TILE_NOTE])

title = "spectrogram-mel · python · letsplot · anyplot.ai"

anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    panel_grid_major=element_blank(),
    panel_grid_minor=element_blank(),
    axis_title=element_text(color=INK, size=12),
    axis_text=element_text(color=INK_SOFT, size=10),
    axis_line=element_line(color=INK_SOFT),
    axis_ticks=element_line(color=INK_SOFT, size=0.3),
    plot_title=element_text(color=INK, size=16),
    legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
    legend_text=element_text(color=INK_SOFT, size=10),
    legend_title=element_text(color=INK, size=10),
    plot_margin=[20, 60, 20, 20],
)

# Note labels sit on a page-colored box so they read on any cell color; no run of loud frames, no layer
note_layer = (
    geom_label(
        aes(x=TILE_TIME, y=TILE_BAND, label=TILE_NOTE),
        data=notes,
        fill=ELEVATED_BG,
        color=INK,
        size=5,
        fontface="bold",
        label_padding=0.25,
        alpha=0.92,
    )
    if len(notes)
    else theme()
)

plot = (
    ggplot(tiles, aes(x=TILE_TIME, y=TILE_BAND, fill=TILE_DB))
    + geom_tile(
        tooltips=layer_tooltips()
        .title("Mel Spectrogram")
        .line(f"@{TILE_TIME}s | @{TILE_HZ} Hz")
        .line(f"Power|@{TILE_DB} dB")
        .min_width(180)
    )
    + note_layer
    + scale_fill_gradientn(
        colors=[ramp_color(SEQ_FIELDS, k / 255) for k in range(256)], name="Power\n(dB)", limits=[db_min, db_max]
    )
    + scale_y_continuous(breaks=label_pos.tolist(), labels=label_text, expand=[0, 0])
    + scale_x_continuous(expand=[0, 0])
    + labs(x=TIME, y="Frequency (Hz)", title=title)
    + ggsize(800, 450)
    + anyplot_theme
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
