"""anyplot.ai
spectrogram-basic: Spectrogram Time-Frequency Heatmap
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    coord_cartesian,
    element_line,
    element_rect,
    element_text,
    geom_tile,
    ggplot,
    labs,
    scale_fill_gradientn,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)
from scipy import signal


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp (fields: colored cells fill the plot), as (position, hex) stops
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
DB_RANGE = 50  # color scale spans 0 dB (peak) down to -DB_RANGE dB
FREQ_MAX = 300  # Hz, top of the frequency axis
WINDOW_S = 0.060  # s, analysis window
HOP_S = 0.012  # s, step between windows
ROW_HZ = 4  # Hz, height of one frequency row

# Columns: set these to your table's column names
TIME = "Time (s)"  # role: sample_rate
AMPLITUDE = "Amplitude"  # role: signal
FREQUENCY = "Frequency (Hz)"  # role: extra
POWER = "Power (dB re peak)"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("signal.csv")
rng = np.random.default_rng(42)
sample_rate = 1000  # Hz
duration = 5.0  # seconds
beat_period = 60 / 72  # 72 beats per minute
t = np.arange(int(sample_rate * duration)) / sample_rate
heart = np.zeros_like(t)
for start in np.arange(0.15, duration, beat_period):
    for offset, length, pitch, gain in [(0.0, 0.12, 50, 1.0), (0.3, 0.08, 90, 0.7)]:
        tau = t - (start + offset)
        inside = (tau >= 0) & (tau < length)
        envelope = np.where(inside, np.sin(np.pi * np.clip(tau, 0, length) / length) ** 2, 0)
        # fundamental plus fading harmonics, so energy falls away toward 200 Hz
        tone = sum(np.sin(2 * np.pi * pitch * k * tau) / k**3 for k in range(1, 1 + int(200 // pitch)))
        heart += gain * envelope * tone
heart += 0.02 * rng.standard_normal(len(t))
df = pd.DataFrame({TIME: t, AMPLITUDE: heart})

# Plot: reads only df and the constants above
fs = 1 / df[TIME].diff().median()
window = max(round(WINDOW_S * fs), 8)
hop = max(round(HOP_S * fs), 1)
pad = window // 2  # reflect-pad so the first and last windows are centered on the ends of the recording
frequencies, times, Sxx = signal.spectrogram(
    np.pad(df[AMPLITUDE].to_numpy(), pad, mode="reflect"),
    fs=fs,
    window="hann",
    nperseg=window,
    noverlap=window - hop,
    nfft=max(round(fs / ROW_HZ), window),
)
times = times - pad / fs + df[TIME].min()
time_grid, freq_grid = np.meshgrid(times, frequencies)
cells = pd.DataFrame(
    {TIME: time_grid.ravel(), FREQUENCY: freq_grid.ravel(), POWER: 10 * np.log10(Sxx.ravel() / Sxx.max() + 1e-12)}
)
cells = cells[cells[FREQUENCY] <= FREQ_MAX]
cells[POWER] = cells[POWER].clip(-DB_RANGE, 0)

anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG),
    panel_grid_major=element_line(color=INK, size=0.3, alpha=0.15),
    panel_grid_minor=element_line(color=INK, size=0.2, alpha=0.05),
    axis_title=element_text(color=INK, size=10),
    axis_text=element_text(color=INK_SOFT, size=8),
    axis_line=element_line(color=INK_SOFT),
    plot_title=element_text(color=INK, size=12, weight="bold"),
    legend_background=element_rect(fill=ELEVATED_BG, color="none"),
    legend_key=element_rect(fill=ELEVATED_BG, color="none"),
    legend_text=element_text(color=INK_SOFT, size=8),
    legend_title=element_text(color=INK, size=9),
    figure_size=(8, 4.5),
    text=element_text(size=7),
)

plot = (
    ggplot(cells, aes(x=TIME, y=FREQUENCY, fill=POWER))
    + geom_tile(width=HOP_S, height=ROW_HZ)
    + scale_fill_gradientn(
        colors=[c for _, c in SEQ_FIELDS],
        values=[p for p, _ in SEQ_FIELDS],
        limits=(-DB_RANGE, 0),
        breaks=list(range(-DB_RANGE, 1, 10)),
    )
    + scale_x_continuous(expand=(0, 0), breaks=list(range(0, int(df[TIME].max()) + 1)))
    + scale_y_continuous(expand=(0, 0), breaks=list(range(0, FREQ_MAX + 1, 50)))
    + coord_cartesian(xlim=(df[TIME].min(), df[TIME].max()), ylim=(0, FREQ_MAX), expand=False)
    + labs(title="Heart Sounds · spectrogram-basic · python · plotnine · anyplot.ai")
    + theme_minimal()
    + anyplot_theme
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
