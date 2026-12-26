""" anyplot.ai
spectrogram-basic: Spectrogram Time-Frequency Heatmap
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 85/100 | Updated: 2026-12-26
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap
from scipy import signal


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp for fields (colored cells that fill the plot), stops per theme
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_FIELDS)

# Constants
WINDOW_MS = 23  # analysis window length
HOP_MS = 4  # window step
DB_FLOOR, DB_STEP = -60, 10  # color range in dB re peak, one colorbar tick per step
POWER_FLOOR = 1e-14  # avoids log of zero in the dB conversion
TIME_TICK_STEP = 0.2  # seconds
FREQ_TICK_STEP = 1000  # Hz

# Columns: set these to your table's column names
SIGNAL = "Amplitude"  # role: signal
SAMPLE_RATE = "Sample rate (Hz)"  # role: sample_rate

# Data: replace this block with your own table, for example df = pd.read_csv("recording.csv")
# Invented 2.2 s bird song at 16 kHz: nine falling notes, a louder flourish, and a hiss that grows toward low pitches
rng = np.random.default_rng(42)
_sample_rate = 16000  # Hz
_t = np.arange(int(2.2 * _sample_rate)) / _sample_rate
_freq = np.zeros_like(_t)  # instantaneous frequency of the singing voice, Hz
_amp = np.zeros_like(_t)
for _i, _f0 in enumerate(np.linspace(6200, 4900, 9)):  # nine notes of 55 ms, one every 130 ms
    _s = (_t >= _i * 0.130) & (_t < _i * 0.130 + 0.055)
    _u = (_t[_s] - _i * 0.130) / 0.055
    _freq[_s] = _f0 - 2000 * _u  # each falls by about 2 kHz
    _amp[_s] = 0.45 * np.sin(np.pi * _u) ** 2
_s = (_t >= 1.45) & (_t < 1.75)  # 0.3 s flourish: up and down twice between 2.5 and 5.6 kHz
_u = (_t[_s] - 1.45) / 0.3
_freq[_s] = 4050 - 1550 * np.cos(4 * np.pi * _u)
_amp[_s] = np.sin(np.pi * _u)
_voice = _amp * np.sin(2 * np.pi * np.cumsum(_freq) / _sample_rate)
_spectrum = np.fft.rfft(rng.standard_normal(len(_t)))
_spectrum /= 1 + (np.fft.rfftfreq(len(_t), 1 / _sample_rate) / 800) ** 1.2  # more hiss at low pitches
_hiss = np.fft.irfft(_spectrum, len(_t))
df = pd.DataFrame({SIGNAL: _voice + 0.06 * _hiss, SAMPLE_RATE: _sample_rate})

# Plot: reads only df and the constants above
sample_rate = df[SAMPLE_RATE].median()
samples = df[SIGNAL].interpolate(limit_direction="both").to_numpy()  # a gap in the signal is bridged, not zeroed
window = round(WINDOW_MS / 1000 * sample_rate)
hop = round(HOP_MS / 1000 * sample_rate)
frequencies, times, power = signal.spectrogram(
    samples, fs=sample_rate, window="hann", nperseg=window, noverlap=window - hop
)
power_db = 10 * np.log10(power + POWER_FLOOR)
power_db -= power_db.max()  # 0 dB is the strongest cell

# Heatmap cell units: cell i covers [i, i + 1] and holds the window centered at times[i]; low frequencies at the bottom
n_freq = power_db.shape[0]
time_values = np.arange(TIME_TICK_STEP, times[-1] + 1e-9, TIME_TICK_STEP)
time_ticks = (time_values - times[0]) / (times[1] - times[0]) + 0.5
freq_values = np.arange(0, frequencies[-1] + 1e-9, FREQ_TICK_STEP)
freq_ticks = n_freq - 0.5 - freq_values / (frequencies[1] - frequencies[0])

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

sns.heatmap(
    power_db[::-1],
    ax=ax,
    cmap=imprint_seq,
    vmin=DB_FLOOR,
    vmax=0,
    cbar=True,
    cbar_kws={"label": "Power (dB re peak)", "shrink": 0.85, "pad": 0.02, "ticks": np.arange(DB_FLOOR, 1, DB_STEP)},
    xticklabels=False,
    yticklabels=False,
    rasterized=True,
)

# Style
title = "Song of a Small Bird · spectrogram-basic · python · seaborn · anyplot.ai"
ax.set_title(title, fontsize=12, color=INK, pad=10)
ax.set_xticks(time_ticks, [f"{v:.1f}" for v in time_values], rotation=0)
ax.set_yticks(freq_ticks, [f"{v / 1000:g}" for v in freq_values], rotation=0)
ax.set_xlabel("Time (s)", fontsize=10, color=INK)
ax.set_ylabel("Frequency (kHz)", fontsize=10, color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
for spine in ax.spines.values():
    spine.set_color(INK_SOFT)

cbar = ax.collections[0].colorbar
cbar.ax.tick_params(labelsize=8, colors=INK_SOFT)
cbar.ax.yaxis.label.set_size(10)
cbar.ax.yaxis.label.set_color(INK)
cbar.outline.set_edgecolor(INK_SOFT)

fig.subplots_adjust(left=0.09, right=0.95, top=0.92, bottom=0.12)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
