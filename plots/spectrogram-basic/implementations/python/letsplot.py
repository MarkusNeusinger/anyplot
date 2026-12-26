"""anyplot.ai
spectrogram-basic: Spectrogram Time-Frequency Heatmap
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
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
WINDOW_S = 0.05  # window length in seconds: the time-frequency resolution trade-off
HOP_S = 0.03  # step between window centers in seconds
FLOOR = 1e-12  # keeps log10 finite where a cell holds no power
DB_RANGE = 50  # the color scale runs from 0 dB (the peak) down to minus this
DB_STEP = 10  # color bar tick spacing in dB

# Columns of the drawn cells, named as the axes and the color bar read
TIME = "Time (s)"
FREQUENCY = "Frequency (Hz)"
POWER = "Power (dB re peak)"

# Data: replace this block with your own table, for example df = pd.read_csv("signal.csv")
rng = np.random.default_rng(42)
fs = 6000
duration = 6.0
t = np.arange(int(fs * duration)) / fs
# A siren alternating 585 and 440 Hz every 0.75 s, heard 6 % higher while approaching and 6 % lower
# after passing at 3.4 s, the pitch gliding down within one tone
tone = np.where((t // 0.75) % 2 == 0, 585.0, 440.0)
doppler = 1.06 - 0.12 * np.clip((t - 3.25) / 0.3, 0, 1)
inst_freq = tone * doppler
phase = 2 * np.pi * np.cumsum(inst_freq) / fs
loudness = 1 / (1 + ((t - 3.4) / 1.2) ** 2)  # loudest at the pass
siren = sum(np.sin(k * phase) / k * (k * inst_freq <= 2500) for k in range(1, 6)) * loudness
# Faint traffic: low rumble plus a little broadband hiss
b, a = signal.butter(1, 500, fs=fs)
traffic = signal.lfilter(b, a, rng.standard_normal(len(t)))
hiss = rng.standard_normal(len(t))
recording = siren + 0.1 * traffic + 0.01 * hiss
df = pd.DataFrame({SIGNAL: recording, SAMPLE_RATE: fs})

# Plot: reads only df and the constants above
rate = df[SAMPLE_RATE].iloc[0]
nperseg = round(WINDOW_S * rate)
frequencies, times, spectrum = signal.stft(
    df[SIGNAL].to_numpy(),
    fs=rate,
    window="hann",
    nperseg=nperseg,
    noverlap=nperseg - round(HOP_S * rate),
    boundary="zeros",
    padded=True,
)
power = np.abs(spectrum) ** 2
power_db = 10 * np.log10(power / np.nanmax(power) + FLOOR)  # dB re the strongest cell
power_db = np.clip(power_db, -DB_RANGE, 0)  # cells below the scale take its lowest color

time_grid, freq_grid = np.meshgrid(times, frequencies)
tiles = pd.DataFrame({TIME: time_grid.ravel(), FREQUENCY: freq_grid.ravel(), POWER: power_db.ravel()}).round(
    {TIME: 3, FREQUENCY: 1, POWER: 1}
)  # rounded for the hover text
tiles = tiles.dropna()  # a window holding a missing sample has no power: its cells stay blank

anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    panel_grid_major=element_blank(),
    panel_grid_minor=element_blank(),
    axis_title=element_text(size=12, color=INK),
    axis_text=element_text(size=10, color=INK_SOFT),
    axis_line=element_line(color=INK_SOFT, size=0.5),
    axis_tooltip=element_blank(),
    plot_title=element_text(size=16, color=INK),
    legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
    legend_title=element_text(size=12, color=INK),
    legend_text=element_text(size=10, color=INK_SOFT),
)

hover = (
    layer_tooltips()
    .line(f"Time|@{{{TIME}}} s")
    .line(f"Frequency|@{{{FREQUENCY}}} Hz")
    .line(f"Power|@{{{POWER}}} dB re peak")
)

plot = (
    ggplot(tiles, aes(x=TIME, y=FREQUENCY, fill=POWER))
    + geom_raster(tooltips=hover)
    + scale_fill_gradientn(
        colors=[ramp_color(SEQ_FIELDS, k / 255) for k in range(256)],
        limits=[-DB_RANGE, 0],
        breaks=list(range(-DB_RANGE, 1, DB_STEP)),
        name=POWER,
    )
    + scale_x_continuous(expand=[0, 0])
    + scale_y_continuous(expand=[0, 0])
    + coord_cartesian(xlim=[times.min(), times.max()], ylim=[frequencies.min(), frequencies.max()])
    + labs(title="Passing Siren · spectrogram-basic · python · letsplot · anyplot.ai")
    + theme_minimal()
    + anyplot_theme
    + ggsize(800, 450)
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
