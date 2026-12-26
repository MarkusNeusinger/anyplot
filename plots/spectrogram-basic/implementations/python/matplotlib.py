""" anyplot.ai
spectrogram-basic: Spectrogram Time-Frequency Heatmap
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 85/100 | Updated: 2026-12-26
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from scipy import signal


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential colormap for fields (spectrogram cells fill the plot), stops per theme
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_FIELDS)

DB_FLOOR = -60  # dB re peak, bottom of the colour scale

# Columns: set these to your table's column names
TIME = "Time (s)"  # role: sample_rate
SIGNAL = "Ground velocity (a.u.)"  # role: signal

# Data: replace this block with your own table, for example df = pd.read_csv("signal.csv")
# An invented two-minute recording of a small local earthquake, sampled at 100 Hz
rng = np.random.default_rng(42)
sample_rate = 100  # Hz
duration = 120.0  # seconds
t = np.arange(int(sample_rate * duration)) / sample_rate
p_onset, s_onset = 20.0, 28.0  # seconds: P wave, then the stronger S wave 8 s later

# Ground noise, growing toward low frequencies
spectrum = np.fft.rfft(rng.standard_normal(len(t)))
freq_axis = np.fft.rfftfreq(len(t), 1 / sample_rate)
spectrum[1:] /= freq_axis[1:] ** 0.9
x = np.fft.irfft(spectrum, n=len(t))
x *= 0.02 / x.std()

# P wave: weak, 2-40 Hz, a few seconds long
p_band = signal.sosfiltfilt(
    signal.butter(4, [2, 40], btype="bandpass", fs=sample_rate, output="sos"), rng.standard_normal(len(t))
)
p_env = np.where(t >= p_onset, np.exp(-(t - p_onset) / 6.0), 0.0) * np.clip((t - p_onset) / 0.5, 0, 1)
x += 0.012 * p_env * p_band / p_band.std()

# S wave and coda: strongest below 10 Hz, high frequencies fade first
band_edges = [0.5, 3, 6, 10, 20, 40]
band_gain = [1.0, 0.5, 0.15, 0.02, 0.004]
for lo, hi, gain in zip(band_edges[:-1], band_edges[1:], band_gain, strict=True):
    band = signal.sosfiltfilt(
        signal.butter(4, [lo, hi], btype="bandpass", fs=sample_rate, output="sos"), rng.standard_normal(len(t))
    )
    decay = 22.0 * (4.0 / np.sqrt(lo * hi)) ** 0.6  # seconds: shorter for higher frequencies
    s_env = np.where(t >= s_onset, np.exp(-(t - s_onset) / decay), 0.0) * np.clip((t - s_onset) / 0.5, 0, 1)
    x += 0.5 * gain * s_env * band / band.std()

df = pd.DataFrame({TIME: t, SIGNAL: x})

# Plot
fs = 1 / df[TIME].diff().median()
nperseg = int(np.clip(round(2.5 * fs), 8, len(df) // 2))  # 2.5 s window
freqs, times, power = signal.spectrogram(
    df[SIGNAL].to_numpy(), fs=fs, nperseg=nperseg, noverlap=int(round(0.9 * nperseg)), scaling="density"
)
power_db = 10 * np.log10(power / power.max())  # dB re peak

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

im = ax.pcolormesh(times, freqs, power_db, shading="gouraud", cmap=imprint_seq, vmin=DB_FLOOR, vmax=0)

cbar = fig.colorbar(im, ax=ax, pad=0.02, ticks=np.arange(DB_FLOOR, 1, 10))
cbar.set_label("Power (dB re peak)", fontsize=10, color=INK)
cbar.ax.tick_params(labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)
cbar.outline.set_edgecolor(INK_SOFT)

ax.set_xlabel(TIME, fontsize=10, color=INK)
ax.set_ylabel("Frequency (Hz)", fontsize=10, color=INK)
ax.set_ylim(0, fs / 2)
ax.set_title(
    "A Small Local Earthquake · spectrogram-basic · python · matplotlib · anyplot.ai",
    fontsize=10,
    fontweight="medium",
    color=INK,
)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)

for spine in ("top", "right"):
    ax.spines[spine].set_visible(False)
for spine in ("left", "bottom"):
    ax.spines[spine].set_color(INK_SOFT)

fig.subplots_adjust(left=0.08, right=0.97, top=0.92, bottom=0.12)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
