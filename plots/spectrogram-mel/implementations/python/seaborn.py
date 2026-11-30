"""anyplot.ai
spectrogram-mel: Mel-Spectrogram for Audio Analysis
Library: seaborn 0.13.2 | Python 3.13.13
Quality: pending | Updated: 2026-06-03
"""

import os
import sys


# Avoid seaborn.py (this file) being imported as the seaborn package itself
_script_dir = os.path.dirname(os.path.abspath(__file__))
if _script_dir in sys.path:
    sys.path.remove(_script_dir)

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap
from scipy.signal import stft


sys.path.insert(0, _script_dir)

# Theme tokens — Imprint palette + theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BRAND = "#009E73"  # Imprint palette pos 1 — first series

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for fields (colored cells fill the plot), stops per theme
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

# Constants
N_FFT = 2048  # STFT window length (typical parameter)
HOP_LENGTH = 512  # STFT hop (typical parameter)
DB_RANGE = 80  # dynamic range shown below the 0 dB peak
TICK_HZ = [100, 200, 500, 1000, 2000, 4000, 8000]  # key frequencies labelled on the mel axis

# Columns: set these to your table's column names
TIME = "Time (s)"  # role: extra
AUDIO = "Amplitude"  # role: audio_signal
SAMPLE_RATE = "Sample rate (Hz)"  # role: sample_rate
N_MELS = "Mel bands"  # role: n_mels
VOWEL = "Vowel"  # role: extra
FUNDAMENTAL = "Fundamental F0 (Hz)"  # role: extra

# Data: replace this block with your own table, one row per audio sample, for example df = pd.read_csv("audio.csv")
np.random.seed(42)
sample_rate = 22050
duration = 4.0
n_mels = 128
f0 = 130.0  # glottal fundamental frequency (male voice, Hz)

t = np.linspace(0, duration, int(sample_rate * duration), endpoint=False)

# IPA vowels with [F1, F2, F3] formant frequencies — each vowel has a distinct
# spectral envelope that produces characteristic formant bands in the mel-spectrogram
vowels = [
    ("/a/", [780, 1200, 2600]),  # "father" — open central vowel
    ("/e/", [500, 1750, 2500]),  # "bed"    — mid front vowel
    ("/i/", [240, 2600, 3100]),  # "beet"   — high front vowel
    ("/o/", [450, 800, 2500]),  # "coat"   — mid back vowel
    ("/u/", [310, 870, 2200]),  # "boot"   — high back vowel
    ("/a/", [780, 1200, 2600]),  # "father" — return (closes the sequence)
]
segment_len = len(t) // len(vowels)
harmonics = f0 * np.arange(1, 50)
bandwidth = 150.0  # formant bandwidth in Hz

audio = np.zeros_like(t)
vowel_per_sample = np.empty(len(t), dtype=object)
for i, (vowel_label, formants) in enumerate(vowels):
    start = i * segment_len
    end = start + segment_len if i < len(vowels) - 1 else len(t)
    seg_t = t[start:end] - t[start]

    # Formant amplitude envelope: sum of Gaussian peaks at F1, F2, F3
    amp_env = sum(np.exp(-((harmonics - f) ** 2) / (2 * bandwidth**2)) for f in formants)
    amp_env /= amp_env.max() + 1e-9

    # Vectorized harmonic synthesis: shape (n_harmonics, segment_len)
    h_matrix = np.sin(2 * np.pi * harmonics[:, np.newaxis] * seg_t[np.newaxis, :])
    seg_signal = amp_env @ h_matrix  # weighted sum → shape (segment_len,)

    # Amplitude shaping: smooth decay + onset transient for natural articulation
    envelope = 0.7 + 0.3 * np.exp(-2.0 * seg_t / (seg_t[-1] + 1e-9))
    audio[start:end] = seg_signal * envelope + 0.3 * np.exp(-80.0 * seg_t)
    vowel_per_sample[start:end] = vowel_label

audio += 0.01 * np.random.randn(len(audio))
audio /= np.abs(audio).max() + 1e-9  # normalize to [-1, 1]

df = pd.DataFrame(
    {TIME: t, AUDIO: audio, VOWEL: vowel_per_sample, SAMPLE_RATE: sample_rate, N_MELS: n_mels, FUNDAMENTAL: f0}
)

# Plot: reads only df and the constants above
sr = int(df[SAMPLE_RATE].iloc[0])
n_mels = min(int(df[N_MELS].iloc[0]), 256)  # keeps the heatmap rasterizable
f0 = float(df[FUNDAMENTAL].iloc[0])
signal = df[AUDIO].interpolate(limit_direction="both").to_numpy()
duration = len(df) / sr

# Vowel segments: consecutive runs of the same label (two /a/ runs stay separate)
segment_id = (df[VOWEL] != df[VOWEL].shift()).cumsum()
seg_times = df.groupby(segment_id, sort=False)[TIME]
seg_start = seg_times.min().to_numpy()
seg_mid = ((seg_times.min() + seg_times.max()) / 2).to_numpy()
seg_label = df.groupby(segment_id, sort=False)[VOWEL].first().to_numpy()
vowel_order = list(dict.fromkeys(df[VOWEL]))
vowel_palette = {v: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, v in enumerate(vowel_order)}

# STFT and power spectrum
freqs_stft, times_stft, Zxx = stft(signal, fs=sr, nperseg=N_FFT, noverlap=N_FFT - HOP_LENGTH)
power_spectrum = np.abs(Zxx) ** 2

# Mel filterbank — fully vectorized with numpy broadcasting (no nested Python loops)
mel_max = 2595.0 * np.log10(1.0 + (sr / 2.0) / 700.0)
mel_points = np.linspace(0.0, mel_max, n_mels + 2)
hz_points = 700.0 * (10.0 ** (mel_points / 2595.0) - 1.0)
bin_indices = np.clip(np.floor((N_FFT + 1) * hz_points / sr).astype(int), 0, len(freqs_stft) - 1)

bin_range = np.arange(len(freqs_stft))  # shape (n_freqs,)
f_l = bin_indices[:-2, np.newaxis]  # shape (n_mels, 1)
f_c = bin_indices[1:-1, np.newaxis]  # shape (n_mels, 1)
f_r = bin_indices[2:, np.newaxis]  # shape (n_mels, 1)
rise_denom = np.where(f_c > f_l, f_c - f_l, 1)
fall_denom = np.where(f_r > f_c, f_r - f_c, 1)
filterbank = np.where((bin_range >= f_l) & (bin_range < f_c), (bin_range - f_l) / rise_denom, 0.0) + np.where(
    (bin_range >= f_c) & (bin_range < f_r), (f_r - bin_range) / fall_denom, 0.0
)

mel_spec = filterbank @ power_spectrum
mel_spec_db = 10 * np.log10(np.maximum(mel_spec, 1e-10))
mel_spec_db -= mel_spec_db.max()  # normalize to 0 dB peak

mel_center_freqs = hz_points[1:-1]
spec_frame = pd.DataFrame(mel_spec_db[::-1])  # flipped so low frequency sits at the bottom

# Waveform and per-vowel amplitude samples (downsampled for speed)
wave = df.iloc[::80]
kde_samples = df.iloc[::20]

fig = plt.figure(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
grid = fig.add_gridspec(3, 2, height_ratios=[1, 4, 2], width_ratios=[60, 1], hspace=0.4, wspace=0.02)
ax_wave = fig.add_subplot(grid[0, 0])
ax_spec = fig.add_subplot(grid[1, 0])
ax_cbar = fig.add_subplot(grid[1, 1])
ax_kde = fig.add_subplot(grid[2, 0])

# Title on waveform panel
title = "spectrogram-mel · python · seaborn · anyplot.ai"
title_fs = round(12 * min(1.0, 67 / len(title)))
ax_wave.set_title(title, fontsize=title_fs, fontweight="medium", pad=8, color=INK)

# Top panel: waveform via seaborn lineplot
sns.lineplot(data=wave, x=TIME, y=AUDIO, ax=ax_wave, color=BRAND, linewidth=1.2, alpha=0.9)
ax_wave.fill_between(wave[TIME], wave[AUDIO], alpha=0.12, color=BRAND)
ax_wave.set_xlim(0, duration)
ax_wave.set_yticks([-1, 0, 1])
ax_wave.set_ylabel("Amp.", fontsize=10, labelpad=4, color=INK)
ax_wave.set_xlabel("")
ax_wave.tick_params(axis="y", labelsize=8, length=2, colors=INK_SOFT)
ax_wave.tick_params(axis="x", labelbottom=False, length=0)

# Vowel IPA labels and segment boundaries on waveform
y_min, y_max = ax_wave.get_ylim()
ax_wave.set_ylim(y_min, y_max + (y_max - y_min) * 0.9)  # headroom so the labels clear the trace
for mid_time, label in zip(seg_mid, seg_label, strict=True):
    ax_wave.text(
        mid_time,
        y_max + (y_max - y_min) * 0.85,
        label,
        ha="center",
        va="top",
        fontsize=9,
        color=BRAND,
        fontweight="bold",
    )
for bnd_time in seg_start[1:]:
    ax_wave.axvline(x=bnd_time, color=INK_SOFT, alpha=0.3, linewidth=0.5, linestyle="--")

sns.despine(ax=ax_wave, bottom=True)

# Middle panel: mel-spectrogram heatmap (seaborn-native)
sns.heatmap(
    spec_frame,
    ax=ax_spec,
    cbar_ax=ax_cbar,
    cmap=imprint_seq,
    vmin=-DB_RANGE,
    vmax=0,
    cbar_kws={"label": "Power (dB)"},
    xticklabels=False,
    yticklabels=False,
    rasterized=True,
)

# Time axis ticks
tick_step = max(0.5, np.ceil(duration / 8 * 2) / 2)  # at most about nine time ticks
x_tick_seconds = np.arange(0, duration + 0.01, tick_step)
x_tick_positions = [np.argmin(np.abs(times_stft - s)) for s in x_tick_seconds]
ax_spec.set_xticks(x_tick_positions)
ax_spec.set_xticklabels([f"{s:.1f}" for s in x_tick_seconds], fontsize=9, color=INK_SOFT)

# Mel frequency axis ticks with Hz labels at perceptually relevant positions
y_ticks, y_labels = [], []
for freq in TICK_HZ:
    if freq < mel_center_freqs[-1]:
        idx = np.argmin(np.abs(mel_center_freqs - freq))
        y_ticks.append(n_mels - 1 - idx)
        y_labels.append(f"{freq // 1000}k" if freq >= 1000 else str(freq))

ax_spec.set_yticks(y_ticks)
ax_spec.set_yticklabels(y_labels, fontsize=9, color=INK_SOFT, rotation=0)

# Colorbar styling
cbar = ax_spec.collections[0].colorbar
cbar.ax.tick_params(labelsize=8, colors=INK_SOFT)
cbar.set_label("Power (dB)", fontsize=9, color=INK)
cbar.outline.set_edgecolor(INK_SOFT)
cbar.outline.set_linewidth(0.5)

# Harmonic annotations on the final segment — show F0 overtone series
x_anno = np.argmin(np.abs(times_stft - seg_mid[-1]))
for h, label in [(1, "F0"), (2, "2F0"), (3, "3F0")]:
    mel_idx = np.argmin(np.abs(mel_center_freqs - f0 * h))
    y_pos = n_mels - 1 - mel_idx
    ax_spec.plot(x_anno, y_pos, marker="<", color=INK, markersize=4, alpha=0.9)
    ax_spec.text(
        x_anno + 2,
        y_pos - (h - 1) * 3.5,
        label,
        fontsize=8,
        color=INK,
        fontweight="bold",
        va="center",
        ha="left",
        bbox={"boxstyle": "round,pad=0.1", "facecolor": ELEVATED_BG, "edgecolor": "none", "alpha": 0.8},
    )

# Vowel boundaries on spectrogram
for bnd_time in seg_start[1:]:
    ax_spec.axvline(x=np.argmin(np.abs(times_stft - bnd_time)), color=INK, alpha=0.3, linewidth=0.5, linestyle="--")

ax_spec.set_xlabel(TIME, fontsize=10, labelpad=6, color=INK)
ax_spec.set_ylabel("Frequency (Hz)", fontsize=10, labelpad=6, color=INK)
ax_spec.tick_params(axis="both", length=2, width=0.5)
sns.despine(ax=ax_spec)

# Bottom panel: amplitude distribution per vowel — seaborn KDE statistical visualization
sns.kdeplot(
    data=kde_samples,
    x=AUDIO,
    hue=VOWEL,
    ax=ax_kde,
    fill=True,
    alpha=0.12,
    linewidth=1.8,
    palette=vowel_palette,
    hue_order=vowel_order,
    bw_adjust=0.8,
)
ax_kde.set_xlabel(AUDIO, fontsize=10, labelpad=4, color=INK)
ax_kde.set_ylabel("Density", fontsize=10, labelpad=4, color=INK)
ax_kde.tick_params(axis="both", labelsize=8, length=2, colors=INK_SOFT)

# Style the KDE legend
legend = ax_kde.get_legend()
if legend:
    sns.move_legend(
        ax_kde,
        "upper right",
        title=None,
        fontsize=8,
        handlelength=1.2,
        handleheight=0.6,
        labelspacing=0.25,
        borderpad=0.4,
    )
    legend = ax_kde.get_legend()
    legend.get_frame().set_facecolor(ELEVATED_BG)
    legend.get_frame().set_edgecolor(INK_SOFT)
    legend.get_frame().set_linewidth(0.5)
    for text in legend.get_texts():
        text.set_color(INK)
        text.set_fontsize(8)

sns.despine(ax=ax_kde)

fig.subplots_adjust(left=0.08, right=0.95, top=0.93, bottom=0.09)

# Save — bbox_inches must stay default (None) to preserve exact 3200×1800 canvas
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
