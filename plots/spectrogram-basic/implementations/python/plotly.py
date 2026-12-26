"""anyplot.ai
spectrogram-basic: Spectrogram Time-Frequency Heatmap
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-21
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from scipy import signal


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint continuous ramp for fields (cells that fill the plot): the strongest level is the darkest
# on the light page and the brightest on the dark page
SEQ_FIELDS = (
    [[0.0, "#66E2B2"], [0.369, "#009E73"], [0.803, "#024582"], [1.0, "#351E45"]]
    if THEME == "light"
    else [[0.0, "#404C02"], [0.487, "#009E73"], [1.0, "#CDD9FF"]]
)

# Constants
MAX_FREQ_HZ = 30  # upper edge of the EEG band of interest
FLOOR_DB = 50  # dynamic range kept below the strongest component, in dB
WINDOW_S = 1.0  # length of each analysis window, in seconds
HOP_S = 0.2  # step between consecutive windows, in seconds
ROW_HZ = 0.25  # height of one frequency row, in Hz

# Columns: set these to your table's column names
TIME = "Time (s)"  # role: extra
SIGNAL = "EEG amplitude (µV)"  # role: signal
SAMPLE_RATE = "Sample rate (Hz)"  # role: sample_rate

# Data: replace this block with your own table, for example df = pd.read_csv("eeg.csv")
rng = np.random.default_rng(42)
fs = 100  # Hz
t = np.arange(0, 60.0, 1 / fs)  # one invented minute of sleep EEG


def swell(freq, phase, period, offset):
    """A slow wave whose amplitude swells and fades with the given period."""
    return np.sin(2 * np.pi * freq * t + phase) * (0.5 + 0.5 * np.sin(2 * np.pi * (t - offset) / period)) ** 2


slow_waves = 40 * swell(0.6, 0.3, 17, 2) + 30 * swell(1.1, 1.0, 11, 5)  # below 1.5 Hz
spindle_centers = [5, 13, 21, 27, 36, 44, 50, 56]  # eight spindles, each about 1 s long
spindle_freqs = [12, 13, 12.5, 13.5, 12, 14, 13, 12.5]  # 12 to 14 Hz
spindle_gains = [1, 0.8, 1, 0.7, 0.9, 1, 0.6, 0.8]
spindles = np.zeros_like(t)
for center, freq, gain in zip(spindle_centers, spindle_freqs, spindle_gains, strict=True):
    spindles += 20 * gain * np.sin(2 * np.pi * freq * t) * np.exp(-0.5 * ((t - center) / 0.25) ** 2)
noise_spectrum = np.fft.rfft(rng.normal(size=len(t)))
noise_spectrum /= np.maximum(np.fft.rfftfreq(len(t), 1 / fs), 0.5)  # background falls with frequency
background = np.fft.irfft(noise_spectrum, len(t))
background *= 14 / background.std()
df = pd.DataFrame({TIME: t, SIGNAL: slow_waves + spindles + background, SAMPLE_RATE: fs})

# Plot: reads only df and the constants above
sample_rate = df[SAMPLE_RATE].iloc[0]
nperseg = round(WINDOW_S * sample_rate)
samples = df[SIGNAL].interpolate(limit_direction="both").to_numpy()  # a gap is bridged, never zero-filled
frequencies, times, power = signal.spectrogram(
    samples,
    fs=sample_rate,
    nperseg=nperseg,
    noverlap=nperseg - round(HOP_S * sample_rate),
    nfft=round(sample_rate / ROW_HZ),
)
times = times + df[TIME].iloc[0]
keep = frequencies <= MAX_FREQ_HZ
frequencies, power = frequencies[keep], power[keep, :]
power_db = 10 * np.log10(power + 1e-12)
power_db -= np.nanmax(power_db)  # dB re peak: the strongest cell is 0 dB

fig = go.Figure(
    go.Heatmap(
        x=times,
        y=frequencies,
        z=power_db,
        zmin=-FLOOR_DB,
        zmax=0,
        colorscale=SEQ_FIELDS,
        colorbar={
            "title": {"text": "Power (dB re peak)", "font": {"size": 12, "color": INK}},
            "tickfont": {"size": 10, "color": INK_SOFT},
            "tickmode": "linear",
            "tick0": -FLOOR_DB,
            "dtick": 10,
            "len": 0.85,
            "thickness": 16,
            "outlinecolor": INK_SOFT,
            "outlinewidth": 1,
        },
        hovertemplate="Time: %{x:.2f} s<br>Frequency: %{y:.1f} Hz<br>Power (dB re peak): %{z:.1f}<extra></extra>",
    )
)

# Style
fig.update_layout(
    autosize=False,
    title={
        "text": "Sleep EEG · spectrogram-basic · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    xaxis={
        "title": {"text": TIME, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "linecolor": INK_SOFT,
        "showgrid": False,
    },
    yaxis={
        "title": {"text": "Frequency (Hz)", "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "linecolor": INK_SOFT,
        "showgrid": False,
        "range": [0, MAX_FREQ_HZ],
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    margin={"l": 80, "r": 40, "t": 80, "b": 60},
)

fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
