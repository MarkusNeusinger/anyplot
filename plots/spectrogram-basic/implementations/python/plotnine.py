"""anyplot.ai
spectrogram-basic: Spectrogram Time-Frequency Heatmap
Library: plotnine 0.15.4 | Python 3.13.13
Quality: pending | Updated: 2026-05-15
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    element_line,
    element_rect,
    element_text,
    geom_tile,
    ggplot,
    labs,
    scale_fill_gradientn,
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
NYQUIST_SHARE = 0.5  # show the lower part of the frequency axis, where the signal lives

# Columns: set these to your table's column names
TIME = "Time (s)"  # role: sample_rate
AMPLITUDE = "Amplitude"  # role: signal
FREQUENCY = "Frequency (Hz)"  # role: extra
POWER = "Power (dB)"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("signal.csv")
np.random.seed(42)
sample_rate = 1000  # Hz
duration = 2.0  # seconds
t = np.linspace(0, duration, int(sample_rate * duration))
chirp_signal = signal.chirp(t, f0=50, f1=200, t1=duration, method="linear")
chirp_signal += 0.3 * np.random.randn(len(chirp_signal))
df = pd.DataFrame({TIME: t, AMPLITUDE: chirp_signal})

# Plot: reads only df and the constants above
fs = 1 / df[TIME].diff().median()
window = min(256, len(df))
frequencies, times, Sxx = signal.spectrogram(df[AMPLITUDE].to_numpy(), fs=fs, nperseg=window, noverlap=window * 7 // 8)
time_grid, freq_grid = np.meshgrid(times + df[TIME].min(), frequencies)
cells = pd.DataFrame({TIME: time_grid.ravel(), FREQUENCY: freq_grid.ravel(), POWER: 10 * np.log10(Sxx.ravel() + 1e-10)})
cells = cells[cells[FREQUENCY] <= NYQUIST_SHARE * cells[FREQUENCY].max()]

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
    + geom_tile()
    + scale_fill_gradientn(colors=[c for _, c in SEQ_FIELDS], values=[p for p, _ in SEQ_FIELDS])
    + labs(title="spectrogram-basic · python · plotnine · anyplot.ai")
    + theme_minimal()
    + anyplot_theme
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
