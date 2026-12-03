""" anyplot.ai
spectrogram-basic: Spectrogram Time-Frequency Heatmap
Library: letsplot 4.11.0 | Python 3.14.10
Quality: 82/100 | Updated: 2026-12-03
"""

import os
from itertools import pairwise

import numpy as np
import pandas as pd
from lets_plot import *
from scipy import signal


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint continuous ramp for fields (colored cells that fill the plot), as (position, hex) stops
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Columns: set these to your table's column names
SIGNAL = "Signal amplitude"  # role: signal
SAMPLE_RATE = "Sample rate (Hz)"  # role: sample_rate

# Constants
NPERSEG = 128  # window length in samples: the time-frequency resolution trade-off
OVERLAP = 0.75  # share of each window shared with the next one
FLOOR = 1e-10  # keeps log10 finite where a cell holds no power

# Data: replace this block with your own table, for example df = pd.read_csv("signal.csv")
rng = np.random.default_rng(42)
fs = 1000
duration = 2.0
t = np.linspace(0, duration, int(fs * duration))
chirp = signal.chirp(t, f0=10, f1=200, t1=duration, method="linear") + 0.1 * rng.standard_normal(len(t))
df = pd.DataFrame({SIGNAL: chirp, SAMPLE_RATE: fs})

# Plot: reads only df and the constants above
rate = df[SAMPLE_RATE].iloc[0]
frequencies, times, Sxx = signal.spectrogram(
    df[SIGNAL].to_numpy(), fs=rate, nperseg=NPERSEG, noverlap=int(NPERSEG * OVERLAP)
)
Sxx_db = 10 * np.log10(Sxx + FLOOR)

time_grid, freq_grid = np.meshgrid(times, frequencies)
tiles = pd.DataFrame({"time": time_grid.ravel(), "frequency": freq_grid.ravel(), "power": Sxx_db.ravel()})
tiles = tiles[tiles["frequency"] <= rate / 4]  # the upper half of the band holds no signal

anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    panel_grid_major=element_line(color=GRID, size=0.3),
    panel_grid_minor=element_blank(),
    axis_title=element_text(size=12, color=INK),
    axis_text=element_text(size=10, color=INK_SOFT),
    axis_line=element_line(color=INK_SOFT, size=0.5),
    plot_title=element_text(size=16, color=INK),
    legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
    legend_title=element_text(size=12, color=INK),
    legend_text=element_text(size=10, color=INK_SOFT),
)

plot = (
    ggplot(tiles, aes(x="time", y="frequency", fill="power"))
    + geom_tile()
    + scale_fill_gradientn(colors=[ramp_color(SEQ_FIELDS, k / 255) for k in range(256)], name="Power (dB)")
    + labs(x="Time (seconds)", y="Frequency (Hz)", title="spectrogram-basic · python · letsplot · anyplot.ai")
    + theme_minimal()
    + anyplot_theme
    + ggsize(800, 450)
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
