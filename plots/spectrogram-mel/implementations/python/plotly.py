"""anyplot.ai
spectrogram-mel: Mel-Spectrogram for Audio Analysis
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from scipy.signal import stft


# Theme-adaptive chrome — Imprint palette
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp for colored cells that fill the plot (fields stops, per theme)
imprint_seq = (
    [[0.0, "#66E2B2"], [0.369, "#009E73"], [0.803, "#024582"], [1.0, "#351E45"]]
    if THEME == "light"
    else [[0.0, "#404C02"], [0.487, "#009E73"], [1.0, "#CDD9FF"]]
)

# Reference line color — theme-adaptive subtle overlay
REF_COLOR = "rgba(74,74,68,0.35)" if THEME == "light" else "rgba(184,183,176,0.35)"

# Constants
N_FFT = 2048  # STFT window length
HOP_LENGTH = 512  # samples between frames
DB_RANGE = 80  # dB shown below the peak
REF_FREQS = [440, 1000, 4000]  # A4, 1 kHz, 4 kHz reference lines (Hz)
FREQ_TICKS = {100: "100", 200: "200", 500: "500", 1000: "1k", 2000: "2k", 4000: "4k", 8000: "8k"}

# Columns: set these to your table's column names
AUDIO_SIGNAL = "Amplitude"  # role: audio_signal
SAMPLE_RATE = "Sample rate (Hz)"  # role: sample_rate
N_MELS = "Mel bands"  # role: n_mels

# Data: replace this block with your own table, for example df = pd.read_csv("audio.csv")
# (one row per audio sample; the sample rate and band count repeat on every row)
np.random.seed(42)
sample_rate = 22050
duration = 4.0
n_samples = int(sample_rate * duration)
t = np.linspace(0, duration, n_samples, endpoint=False)

signal = (
    0.5 * np.sin(2 * np.pi * 440 * t)
    + 0.3 * np.sin(2 * np.pi * 880 * t)
    + 0.2 * np.sin(2 * np.pi * 1320 * t)
    + 0.4 * np.sin(2 * np.pi * (200 + 600 * t / duration) * t)
    + 0.15 * np.sin(2 * np.pi * 3000 * t) * np.exp(-t / 2)
    + 0.1 * np.random.randn(n_samples)
)
# Amplitude envelope: short fade-in, extended fade-out
envelope = np.ones(n_samples)
envelope[: int(0.05 * sample_rate)] = np.linspace(0, 1, int(0.05 * sample_rate))
envelope[-int(0.3 * sample_rate) :] = np.linspace(1, 0, int(0.3 * sample_rate))
signal *= envelope

df = pd.DataFrame({AUDIO_SIGNAL: signal, SAMPLE_RATE: sample_rate, N_MELS: 128})

# Plot
sample_rate = int(df[SAMPLE_RATE].iloc[0])
n_mels = int(df[N_MELS].iloc[0])
signal = df[AUDIO_SIGNAL].to_numpy()
n_samples = len(signal)

# Power STFT
_, time_axis, stft_complex = stft(
    signal, fs=sample_rate, window="hann", nperseg=N_FFT, noverlap=N_FFT - HOP_LENGTH, boundary=None, padded=False
)
stft_matrix = np.abs(stft_complex) ** 2
n_frames = stft_matrix.shape[1]

# Mel filterbank construction
f_min, f_max = 0.0, sample_rate / 2.0
mel_min = 2595.0 * np.log10(1.0 + f_min / 700.0)
mel_max = 2595.0 * np.log10(1.0 + f_max / 700.0)
mel_points = np.linspace(mel_min, mel_max, n_mels + 2)
hz_points = 700.0 * (10.0 ** (mel_points / 2595.0) - 1.0)
freq_bins = np.floor((N_FFT + 1) * hz_points / sample_rate).astype(int)

filterbank = np.zeros((n_mels, N_FFT // 2 + 1))
for m in range(1, n_mels + 1):
    f_left, f_center, f_right = freq_bins[m - 1], freq_bins[m], freq_bins[m + 1]
    for k in range(f_left, f_center):
        if f_center != f_left:
            filterbank[m - 1, k] = (k - f_left) / (f_center - f_left)
    for k in range(f_center, f_right):
        if f_right != f_center:
            filterbank[m - 1, k] = (f_right - k) / (f_right - f_center)

# Mel spectrogram in dB (normalised to 0 dB peak)
mel_spec = filterbank @ stft_matrix
mel_spec = np.maximum(mel_spec, 1e-10)
mel_spec_db = 10.0 * np.log10(mel_spec) - 10.0 * np.log10(mel_spec.max())

# Time and frequency axes
# Rows sit at their mel values on a linear axis; Hz labels go at the mel positions of the ticks
mel_centers = mel_points[1:-1]
mel_step = mel_centers[1] - mel_centers[0]
tick_mels = 2595.0 * np.log10(1.0 + np.array(list(FREQ_TICKS)) / 700.0)

fig = go.Figure(
    data=go.Heatmap(
        z=mel_spec_db,
        x=time_axis,
        y=mel_centers,
        colorscale=imprint_seq,
        colorbar={
            "title": {"text": "Power (dB)", "font": {"size": 12, "color": INK}},
            "tickfont": {"size": 10, "color": INK_SOFT},
            "thickness": 16,
            "len": 0.85,
            "bgcolor": ELEVATED_BG,
            "bordercolor": INK_SOFT,
            "borderwidth": 1,
        },
        zmin=-DB_RANGE,
        zmax=0,
        hovertemplate="Time: %{x:.2f}s<br>Mel: %{y:.0f}<br>Power: %{z:.1f} dB<extra></extra>",
    )
)

fig.update_layout(
    autosize=False,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    title={
        "text": "spectrogram-mel · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    xaxis={
        "title": {"text": "Time (s)", "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "showgrid": False,
        "linecolor": INK_SOFT,
        "zeroline": False,
        "range": [time_axis[0], time_axis[-1]],
    },
    yaxis={
        "title": {"text": "Frequency (Hz)", "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "tickvals": tick_mels,
        "ticktext": list(FREQ_TICKS.values()),
        "showgrid": False,
        "linecolor": INK_SOFT,
        "zerolinecolor": INK_SOFT,
        "range": [mel_centers[0] - mel_step / 2, mel_centers[-1] + mel_step / 2],
    },
    margin={"l": 80, "r": 40, "t": 80, "b": 60},
    hoverlabel={
        "bgcolor": ELEVATED_BG,
        "font_size": 10,
        "font_family": "monospace",
        "font_color": INK,
        "bordercolor": INK_SOFT,
    },
)

# Subtle reference lines at perceptually meaningful frequency bands
for freq in REF_FREQS:
    freq_mel = 2595.0 * np.log10(1.0 + freq / 700.0)
    fig.add_shape(
        type="line",
        x0=time_axis[0],
        x1=time_axis[-1],
        y0=freq_mel,
        y1=freq_mel,
        line={"color": REF_COLOR, "width": 1, "dash": "dot"},
    )

# Annotations guiding viewer through key spectral features
for ann in [
    {"x": 0.5, "hz": 440, "text": "Harmonics (A4)", "ax": 70, "ay": -60},
    {"x": 2.2, "hz": 200 + 300 * 2.2, "text": "Chirp sweep", "ax": 70, "ay": 40},
    {"x": 0.6, "hz": 3000, "text": "Decaying tone", "ax": 70, "ay": -30},
    {"x": 0.3, "hz": 100, "text": "Noise floor", "ax": 70, "ay": -30},
]:
    fig.add_annotation(
        x=ann["x"],
        y=2595.0 * np.log10(1.0 + ann["hz"] / 700.0),
        yref="y",
        text=ann["text"],
        showarrow=True,
        arrowhead=2,
        arrowsize=1.2,
        arrowwidth=1.5,
        arrowcolor=INK_SOFT,
        ax=ann["ax"],
        ay=ann["ay"],
        font={"size": 11, "color": INK, "family": "Arial"},
        bordercolor=INK_SOFT,
        borderwidth=1,
        borderpad=4,
        bgcolor=ELEVATED_BG,
        opacity=0.9,
    )

# Save — canvas: 800×450 × scale=4 → 3200×1800 px (landscape)
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
