"""anyplot.ai
spectrogram-mel: Mel-Spectrogram for Audio Analysis
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap
from scipy.signal import stft


# Theme tokens — Imprint palette + theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order, first series is brand green
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]

# Imprint sequential ramp for filled fields (style guide, "Continuous Data")
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_FIELDS)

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
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Constants — canonical mel-spectrogram parameters and the plot type's reading aids
N_FFT = 2048  # STFT window length
HOP_LENGTH = 512  # samples between frames
DYNAMIC_RANGE_DB = 80  # color scale spans 0 dB down to -80 dB below the loudest cell
TICK_HZ = [200, 500, 1000, 2000, 4000, 8000]  # Hz labels placed on the mel axis
TIME_TICK_STEP = 0.5  # seconds between x ticks

# Columns: set these to your table's column names
TIME = "Time (s)"  # role: extra
AUDIO = "Amplitude"  # role: audio_signal
SAMPLE_RATE = "Sample rate (Hz)"  # role: sample_rate
N_MELS = "Mel bands"  # role: n_mels
VOWEL = "Vowel"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("audio.csv")
# One row per audio sample; the sample rate and mel band count repeat on every row.
np.random.seed(42)
sample_rate = 22050
duration = 4.0
f0 = 130.0  # glottal fundamental frequency (male voice, Hz)
bandwidth = 150.0  # formant bandwidth in Hz

t = np.linspace(0, duration, int(sample_rate * duration), endpoint=False)

# IPA vowels with [F1, F2, F3] formant frequencies — each vowel has a distinct spectral envelope
vowels = [
    ("/a/", [780, 1200, 2600], 1.0),  # "father" — open central vowel, loudest
    ("/e/", [500, 1750, 2500], 0.75),  # "bed"    — mid front vowel
    ("/i/", [240, 2600, 3100], 0.45),  # "beet"   — high front vowel, quiet
    ("/o/", [450, 800, 2500], 0.6),  # "coat"   — mid back vowel
    ("/u/", [310, 870, 2200], 0.3),  # "boot"   — high back vowel, softest
    ("/a/", [780, 1200, 2600], 1.0),  # "father" — return, closes the sequence
]
segment_len = len(t) // len(vowels)
harmonics = f0 * np.arange(1, 50)

audio = np.zeros_like(t)
segment_vowel = np.empty(len(t), dtype=object)
for i, (label, formants, gain) in enumerate(vowels):
    start = i * segment_len
    end = start + segment_len if i < len(vowels) - 1 else len(t)
    seg_t = t[start:end] - t[start]

    # Formant amplitude envelope over the harmonics: Gaussian peaks at F1, F2, F3
    amp_env = sum(np.exp(-((harmonics - f) ** 2) / (2 * bandwidth**2)) for f in formants)
    amp_env /= amp_env.max() + 1e-9

    # Vectorized harmonic synthesis: shape (n_harmonics, segment_len), weighted sum over harmonics
    h_matrix = np.sin(2 * np.pi * harmonics[:, np.newaxis] * seg_t[np.newaxis, :])
    seg_signal = amp_env @ h_matrix

    # Smooth decay plus an onset transient for natural articulation
    envelope = 0.7 + 0.3 * np.exp(-2.0 * seg_t / (seg_t[-1] + 1e-9))
    audio[start:end] = gain * (seg_signal * envelope + 0.3 * np.exp(-80.0 * seg_t))
    segment_vowel[start:end] = label

audio += 0.01 * np.random.randn(len(audio))
audio /= np.abs(audio).max() + 1e-9  # normalize to [-1, 1]

df = pd.DataFrame({TIME: t, AUDIO: audio, SAMPLE_RATE: sample_rate, N_MELS: 128, VOWEL: segment_vowel})

# Plot: reads only df and the constants above
sr = int(df[SAMPLE_RATE].iloc[0])
n_mels = int(df[N_MELS].iloc[0])
signal = df[AUDIO].to_numpy()
duration_s = len(df) / sr

# Vowel segments, in order of appearance: label, start and end time
vowel_codes = pd.factorize(df[VOWEL])[0]  # missing labels get code -1
run_start = np.flatnonzero(np.diff(vowel_codes, prepend=vowel_codes[0] - 1) != 0)
run_end = np.append(run_start[1:], len(df))
run_labels = df[VOWEL].to_numpy()[run_start]
run_start_s = run_start / sr
run_mid_s = (run_start + run_end) / 2 / sr
vowel_order = [v for v in dict.fromkeys(run_labels) if pd.notna(v)]
vowel_palette = {v: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, v in enumerate(vowel_order)}

# STFT power spectrum
freqs_stft, times_stft, Zxx = stft(signal, fs=sr, nperseg=N_FFT, noverlap=N_FFT - HOP_LENGTH)
power_spectrum = np.abs(Zxx) ** 2

# Mel filterbank — triangular filters, fully vectorized with numpy broadcasting
mel_points = np.linspace(0.0, 2595.0 * np.log10(1.0 + (sr / 2.0) / 700.0), n_mels + 2)
hz_points = 700.0 * (10.0 ** (mel_points / 2595.0) - 1.0)
bin_indices = np.clip(np.floor((N_FFT + 1) * hz_points / sr).astype(int), 0, len(freqs_stft) - 1)
bin_range = np.arange(len(freqs_stft))
f_l = bin_indices[:-2, np.newaxis]
f_c = bin_indices[1:-1, np.newaxis]
f_r = bin_indices[2:, np.newaxis]
rise_denom = np.where(f_c > f_l, f_c - f_l, 1)
fall_denom = np.where(f_r > f_c, f_r - f_c, 1)
filterbank = np.where((bin_range >= f_l) & (bin_range < f_c), (bin_range - f_l) / rise_denom, 0.0) + np.where(
    (bin_range >= f_c) & (bin_range < f_r), (f_r - bin_range) / fall_denom, 0.0
)

mel_spec_db = 10 * np.log10(np.maximum(filterbank @ power_spectrum, 1e-10))
mel_spec_db -= mel_spec_db.max()  # 0 dB at the loudest cell
mel_center_freqs = hz_points[1:-1]

# Rows run low to high frequency; flip so low frequencies sit at the bottom of the heatmap
df_spec = pd.DataFrame(mel_spec_db[::-1])

# Fundamental of the voice: the strongest low-frequency bin of the whole signal
low_band = (freqs_stft > 0) & (freqs_stft <= max(300, 4 * freqs_stft[1]))
fundamental = freqs_stft[low_band][np.argmax(power_spectrum[low_band].mean(axis=1))]


def frame_position(seconds):
    """Heatmap column (cell center) for a time in seconds."""
    return np.interp(seconds, times_stft, np.arange(len(times_stft)) + 0.5)


fig = plt.figure(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
grid = fig.add_gridspec(3, 2, height_ratios=[1.5, 4, 2], width_ratios=[40, 1])
ax_wave = fig.add_subplot(grid[0, 0])
ax_spec = fig.add_subplot(grid[1, 0])
ax_kde = fig.add_subplot(grid[2, 0])
ax_cbar = fig.add_subplot(grid[1, 1])

title = "spectrogram-mel · python · seaborn · anyplot.ai"
title_fs = round(12 * min(1.0, 67 / len(title)))
ax_wave.set_title(title, fontsize=title_fs, fontweight="medium", pad=8, color=INK)

# Top panel: waveform
sns.lineplot(data=df, x=TIME, y=AUDIO, ax=ax_wave, color=BRAND, linewidth=0.6, estimator=None, errorbar=None)
ax_wave.fill_between(df[TIME], df[AUDIO], alpha=0.15, color=BRAND, linewidth=0)
ax_wave.set_xlim(0, duration_s)
ax_wave.set_ylim(-1.05, 1.75)  # headroom above the waveform for the vowel labels
ax_wave.set_yticks([-1, 0, 1])
ax_wave.set_ylabel("Amp.", fontsize=10)
ax_wave.set_xlabel("")
ax_wave.tick_params(axis="y", labelsize=8)
ax_wave.tick_params(axis="x", labelbottom=False, length=0)
for mid, label in zip(run_mid_s, run_labels, strict=True):
    ax_wave.text(mid, 1.1, label, ha="center", va="bottom", fontsize=9, color=INK, fontweight="bold")
for bnd in run_start_s[1:]:
    ax_wave.axvline(bnd, color=INK_SOFT, alpha=0.4, linewidth=0.6, linestyle="--")

# Middle panel: mel-spectrogram heatmap with contiguous cells, one per frame and mel band
sns.heatmap(
    df_spec,
    ax=ax_spec,
    cmap=imprint_seq,
    vmin=-DYNAMIC_RANGE_DB,
    vmax=0,
    cbar_ax=ax_cbar,
    cbar_kws={"label": "Power (dB)"},
    xticklabels=False,
    yticklabels=False,
    rasterized=True,
)

# Time axis in seconds
x_tick_seconds = np.arange(0, duration_s + 1e-9, TIME_TICK_STEP)
ax_spec.set_xticks(frame_position(x_tick_seconds))
ax_spec.set_xticklabels([f"{s:.1f}" for s in x_tick_seconds], rotation=0)

# Mel frequency axis, labelled in Hz at perceptually spaced positions
shown_hz = [f for f in TICK_HZ if f <= sr / 2]
y_ticks = [n_mels - 0.5 - np.argmin(np.abs(mel_center_freqs - f)) for f in shown_hz]
ax_spec.set_yticks(y_ticks)
ax_spec.set_yticklabels([f"{f / 1000:g}k" if f >= 1000 else str(f) for f in shown_hz], rotation=0)

# Vowel boundaries
for bnd in run_start_s[1:]:
    ax_spec.axvline(frame_position(bnd), color=INK_SOFT, alpha=0.5, linewidth=0.6, linestyle="--")

# Harmonic series of the fundamental, marked at the right edge of the last vowel
x_anno = frame_position(run_mid_s[-1])
for k, label in [(1, "F0"), (2, "2F0"), (3, "3F0")]:
    y_pos = n_mels - 0.5 - np.argmin(np.abs(mel_center_freqs - k * fundamental))
    ax_spec.plot(x_anno, y_pos, marker="<", color=INK, markersize=4, alpha=0.9)
    ax_spec.text(
        x_anno + 2,
        y_pos,
        label,
        fontsize=8,
        color=INK,
        fontweight="bold",
        va="center",
        ha="left",
        bbox={"boxstyle": "round,pad=0.05", "facecolor": ELEVATED_BG, "edgecolor": "none", "alpha": 0.9},
    )

ax_spec.set_xlabel(TIME, fontsize=10)
ax_spec.set_ylabel("Frequency (Hz)", fontsize=10)
ax_spec.tick_params(axis="both", labelsize=8, length=2, width=0.5)

ax_cbar.set_ylabel("Power (dB)", fontsize=10, color=INK)
ax_cbar.tick_params(labelsize=8, colors=INK_SOFT, length=2, width=0.5)
ax_cbar.spines[:].set_visible(False)

# Bottom panel: amplitude distribution per vowel, each normalized to unit area
sns.kdeplot(
    data=df,
    x=AUDIO,
    hue=VOWEL,
    hue_order=vowel_order,
    palette=vowel_palette,
    ax=ax_kde,
    fill=True,
    alpha=0.1,
    linewidth=1.8,
    common_norm=False,
    bw_adjust=0.8,
)
sns.move_legend(
    ax_kde,
    "upper right",
    ncol=len(vowel_order),
    title=None,
    fontsize=8,
    frameon=True,
    handlelength=1.2,
    columnspacing=1.0,
)
ax_kde.set_xlabel(AUDIO, fontsize=10)
ax_kde.set_ylabel("Density", fontsize=10)
ax_kde.tick_params(axis="both", labelsize=8, length=2)

legend = ax_kde.get_legend()
legend.get_frame().set_linewidth(0.5)
for text in legend.get_texts():
    text.set_color(INK)

for ax in (ax_wave, ax_spec, ax_kde):
    sns.despine(ax=ax, top=True, right=True)
    for sp in ax.spines.values():
        sp.set_edgecolor(INK_SOFT)
        sp.set_linewidth(0.5)

# Save — bbox_inches stays default (None) to keep the exact 3200×1800 canvas
plt.tight_layout(h_pad=0.4)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
