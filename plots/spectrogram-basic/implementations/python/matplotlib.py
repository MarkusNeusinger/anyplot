"""anyplot.ai
spectrogram-basic: Spectrogram Time-Frequency Heatmap
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: pending | Updated: 2026-11-21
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

# Imprint continuous ramp for fields (cells that fill the plot), with the stops of each theme
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_FIELDS)

# Columns: set these to your table's column names
TIME = "Time (s)"  # role: time
SIGNAL = "Ground motion (a.u.)"  # role: signal

# Data: replace this block with your own table, for example df = pd.read_csv("signal.csv")
rng = np.random.default_rng(7)
sample_rate = 100  # Hz
duration = 120.0  # seconds
t = np.arange(int(sample_rate * duration)) / sample_rate
freq_bins = np.fft.rfftfreq(len(t), 1 / sample_rate)


def band_noise(low, high):
    """White noise restricted to the band low..high Hz."""
    spectrum = np.fft.rfft(rng.standard_normal(len(t)))
    spectrum[(freq_bins < low) | (freq_bins >= high)] = 0
    return np.fft.irfft(spectrum, len(t))


# Ground noise, growing toward low frequencies
ground = np.fft.irfft(np.fft.rfft(rng.standard_normal(len(t))) / (1 + freq_bins / 2.0), len(t))
x = ground / ground.std() * 0.003

# Earthquake: bands of noise, each with its own envelope. Higher bands fade sooner.
p_onset, s_onset = 20.0, 28.0
for low in range(0, 50, 5):
    centre = low + 2.5
    wave = band_noise(low, low + 5)
    wave /= wave.std()

    # Weak P wave reaching up to 40 Hz
    if centre < 40:
        p_rise = np.clip((t - p_onset) / 0.5, 0, 1)
        x += 0.02 * wave * p_rise * np.exp(-(t - p_onset).clip(0) / 4.0) * np.exp(-centre / 60)

    # Much stronger S wave, strongest below 10 Hz, coda fading over a minute
    s_rise = np.clip((t - s_onset) / 1.0, 0, 1)
    tau = 28.0 / (1 + centre / 6.0)
    s_amp = 1.0 * np.exp(-((centre / 9.0) ** 2) * 0.55) / (1 + (centre / 12.0) ** 2)
    x += s_amp * 0.9 * wave * s_rise * np.exp(-(t - s_onset).clip(0) / tau)

df = pd.DataFrame({TIME: t, SIGNAL: x})

# Plot
fs = 1 / df[TIME].diff().median()
window = 2.5  # seconds
nperseg = min(max(round(window * fs), 8), len(df) // 2)
freqs, times, power = signal.spectrogram(
    df[SIGNAL].to_numpy(), fs=fs, nperseg=nperseg, noverlap=round(0.9 * nperseg), scaling="density"
)
power_db = 10 * np.log10(power / power.max() + 1e-12)
times = times + df[TIME].min()

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

im = ax.pcolormesh(times, freqs, power_db, shading="gouraud", cmap=imprint_seq, vmin=-60, vmax=0, rasterized=True)

cbar = fig.colorbar(im, ax=ax, pad=0.02, ticks=np.arange(-60, 1, 10))
cbar.set_label("Power (dB re peak)", fontsize=10, color=INK)
cbar.ax.tick_params(labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)
cbar.outline.set_edgecolor(INK_SOFT)

title = "A Small Local Earthquake · spectrogram-basic · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12
ax.set_xlabel(TIME, fontsize=10, color=INK)
ax.set_ylabel("Frequency (Hz)", fontsize=10, color=INK)
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)
ax.set_xlim(df[TIME].min(), df[TIME].max())
ax.set_ylim(0, fs / 2)
ax.set_xticks(np.arange(0, df[TIME].max() + 1, 20))
ax.set_yticks(np.arange(0, fs / 2 + 1, 10))

for spine in ("top", "right"):
    ax.spines[spine].set_visible(False)
for spine in ("left", "bottom"):
    ax.spines[spine].set_color(INK_SOFT)

fig.subplots_adjust(left=0.08, right=0.97, top=0.92, bottom=0.12)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
