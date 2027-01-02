""" anyplot.ai
waveform-audio: Audio Waveform Plot
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 87/100 | Updated: 2027-01-02
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.patches import Patch


# Theme tokens — Imprint palette + theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
BRAND = "#009E73"  # Imprint palette position 1 — ALWAYS first series

sns.set_theme(
    style="ticks",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.edgecolor": INK_SOFT,
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": INK_SOFT,
        "ytick.color": INK_SOFT,
        "grid.color": INK,
        "grid.alpha": 0.15,
        "grid.linewidth": 0.8,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Columns: set these to your table's column names
TIME = "Time (s)"  # role: time
AMPLITUDE = "Amplitude"  # role: amplitude
LOWEST_TONE_HZ = 220  # lowest strong tone of the clip; sets the minimum bin width

# Data: replace this block with your own table, for example df = pd.read_csv("clip.csv")
np.random.seed(42)
sample_rate = 22050
duration = 1.0
num_samples = int(sample_rate * duration)
time = np.linspace(0, duration, num_samples)

base_freq = LOWEST_TONE_HZ
segments = [
    np.linspace(0, 1, int(num_samples * 0.05)),
    np.ones(int(num_samples * 0.15)),
    np.exp(-3 * np.linspace(0, 1, int(num_samples * 0.3))),
    np.linspace(0.05, 0.8, int(num_samples * 0.1)),
    np.ones(int(num_samples * 0.1)),
    np.exp(-2 * np.linspace(0, 1, int(num_samples * 0.3))),
]
amplitude_envelope = np.concatenate(segments)
if len(amplitude_envelope) < num_samples:
    amplitude_envelope = np.pad(
        amplitude_envelope, (0, num_samples - len(amplitude_envelope)), constant_values=amplitude_envelope[-1]
    )
amplitude_envelope = amplitude_envelope[:num_samples]

signal = (
    0.6 * np.sin(2 * np.pi * base_freq * time)
    + 0.25 * np.sin(2 * np.pi * base_freq * 2 * time)
    + 0.1 * np.sin(2 * np.pi * base_freq * 3 * time)
    + 0.05 * np.sin(2 * np.pi * base_freq * 5 * time)
)
signal *= amplitude_envelope
signal += np.random.normal(0, 0.01, num_samples)
signal = np.clip(signal, -1.0, 1.0)

df = pd.DataFrame({TIME: time, AMPLITUDE: signal})

# Plot: reads only df and the constants above
# Bin samples for seaborn's percentile-band rendering: each bin spans at least one full cycle of the
# lowest tone (sample rate / LOWEST_TONE_HZ, rounded up), so every bin holds a true peak
n_samples = len(df)
time_span = df[TIME].max() - df[TIME].min()
sample_rate_hz = (n_samples - 1) / time_span if time_span > 0 else float(n_samples)
chunk_size = min(n_samples, int(np.ceil(sample_rate_hz / LOWEST_TONE_HZ)))
num_chunks = n_samples // chunk_size
time_chunked = df[TIME].to_numpy()[: num_chunks * chunk_size].reshape(num_chunks, chunk_size)
signal_chunked = df[AMPLITUDE].to_numpy()[: num_chunks * chunk_size].reshape(num_chunks, chunk_size)

env_time = time_chunked.mean(axis=1)
env_max = signal_chunked.max(axis=1)
env_min = signal_chunked.min(axis=1)

# Classify bins as Loud vs Quiet via smoothed RMS
kernel = np.ones(5) / 5
env_max_smooth = np.convolve(env_max, kernel, mode="same")
env_min_smooth = np.convolve(env_min, kernel, mode="same")
smooth_kernel = np.ones(15) / 15
rms = np.sqrt(np.convolve((env_max_smooth - env_min_smooth) ** 2, smooth_kernel, mode="same"))
rms_threshold = np.median(rms) * 1.1

# Long-form table: every sample labeled with its time-bin center
# seaborn lineplot errorbar=('pi', 100) => 0th-100th percentile = envelope min/max
df_long = pd.DataFrame({TIME: np.repeat(env_time, chunk_size), AMPLITUDE: signal_chunked.flatten()})

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)

# Primary waveform: seaborn-native percentile band renders the full amplitude range at each
# time bin; the mean line is hidden because it only traces an aliasing artefact of the binning
sns.lineplot(
    data=df_long, x=TIME, y=AMPLITUDE, color=BRAND, errorbar=("pi", 100), linewidth=0, err_kws={"alpha": 0.4}, ax=ax
)

# Quiet regions: secondary matplotlib overlay with muted tone to distinguish dynamics
quiet_mask = rms <= rms_threshold
quiet_sections = np.ma.clump_unmasked(np.ma.masked_where(~quiet_mask, quiet_mask))
for sl in quiet_sections:
    start = max(0, sl.start - 1)
    stop = min(len(env_time), sl.stop + 1)
    ax.fill_between(
        env_time[start:stop],
        env_max[start:stop],
        env_min[start:stop],
        color=INK_MUTED,
        alpha=0.35,
        linewidth=0,
        zorder=3,
    )

# Zero-line reference
ax.axhline(y=0, color=INK_SOFT, linewidth=0.8, alpha=0.5, zorder=2)

# Annotations for musical dynamics — kept as storytelling (reviewed strength)
# Placed in axes fractions so they stay put whatever the data range
for text, (fx, fy), tone in [("Attack + Sustain", (0.10, 0.871), INK_SOFT), ("Decay", (0.38, 0.605), INK_MUTED)]:
    ax.annotate(
        text,
        xy=(fx, fy),
        xycoords="axes fraction",
        fontsize=8,
        color=tone,
        fontstyle="italic",
        ha="center",
        va="bottom",
    )

# Legend
legend_elements = [
    Patch(facecolor=BRAND, alpha=0.4),
    (Patch(facecolor=BRAND, alpha=0.4), Patch(facecolor=INK_MUTED, alpha=0.35)),
]
ax.legend(
    handles=legend_elements,
    labels=["Loud", "Quiet"],
    loc="upper right",
    fontsize=8,
    framealpha=0.85,
    facecolor=ELEVATED_BG,
    edgecolor=INK_SOFT,
)

# Style
title = "waveform-audio · python · seaborn · anyplot.ai"
ax.set_xlabel(TIME, fontsize=10, color=INK)
ax.set_ylabel(AMPLITUDE, fontsize=10, color=INK)
ax.set_title(title, fontsize=12, fontweight="medium", color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
peak = max(1.0, float(df[AMPLITUDE].abs().max()))
ax.set_ylim(-peak * 1.05, peak * 1.05)
ax.set_xlim(df[TIME].min(), df[TIME].max())
sns.despine(ax=ax)

# Save — no bbox_inches='tight': figsize×dpi yields exact 3200×1800 px canvas
plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
