""" anyplot.ai
spectrum-basic: Frequency Spectrum Plot
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 82/100 | Updated: 2026-12-26
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.ticker import MaxNLocator
from scipy.signal import find_peaks


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
MIN_PROMINENCE = 0.25  # a clear peak rises this share of the amplitude range above its surroundings

# Columns: set these to your table's column names
FREQUENCY = "Frequency (Hz)"  # role: frequency
AMPLITUDE = "Power density (dB re 1 µV²/Hz)"  # role: amplitude

# Data: replace this block with your own table, for example df = pd.read_csv("spectrum.csv")
# Invented resting EEG, eyes closed, averaged over many records: a 1/f-like floor and an alpha hump at 10 Hz
rng = np.random.default_rng(42)
frequencies = 1 + 0.125 * np.arange(353)  # 1 to 45 Hz
floor_db = 19 - 22 * np.log(frequencies) / np.log(30)  # 19 dB at 1 Hz down to -3 dB at 30 Hz
alpha_hump = 11.9 * np.exp(-0.5 * ((frequencies - 10) / 1.1) ** 2)  # alpha rhythm near 10 Hz
power_db = floor_db + alpha_hump + rng.normal(0, 0.3, frequencies.size)
df = pd.DataFrame({FREQUENCY: frequencies, AMPLITUDE: power_db})

# Plot: reads only df and the constants above
freq = df[FREQUENCY].to_numpy()
amp = df[AMPLITUDE].to_numpy()

# Dominant components: clear peaks only, one label each
peak_idx, _ = find_peaks(amp, prominence=MIN_PROMINENCE * np.ptp(amp))
peaks = df.iloc[peak_idx]

floor = np.floor(np.nanmin(amp) / 10) * 10
top = np.nanmax(amp) + 0.12 * (np.nanmax(amp) - floor)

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
        "grid.alpha": 0.10,
    },
)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

sns.lineplot(data=df, x=FREQUENCY, y=AMPLITUDE, ax=ax, color=IMPRINT_PALETTE[0], linewidth=1.2)
ax.fill_between(freq, amp, floor, color=IMPRINT_PALETTE[0], alpha=0.25, linewidth=0)

# Peak highlights, each labelled with its frequency
sns.scatterplot(
    data=peaks,
    x=FREQUENCY,
    y=AMPLITUDE,
    ax=ax,
    color=IMPRINT_PALETTE[1],
    s=45,
    edgecolor=PAGE_BG,
    linewidth=0.8,
    zorder=3,
)
for _, row in peaks.iterrows():
    ax.annotate(
        f"{row[FREQUENCY]:.0f} Hz",
        xy=(row[FREQUENCY], row[AMPLITUDE]),
        xytext=(0, 10),
        textcoords="offset points",
        ha="center",
        fontsize=8,
        color=INK,
    )

# Linear frequency axis for a limited band
ax.xaxis.set_major_locator(MaxNLocator(nbins=10, integer=True))
ax.set_xlim(np.nanmin(freq), np.nanmax(freq))
ax.set_ylim(floor, top)

# Style
ax.set_title(
    "Resting EEG, Eyes Closed · spectrum-basic · python · seaborn · anyplot.ai",
    fontsize=11,
    fontweight="medium",
    color=INK,
)
ax.set_xlabel(FREQUENCY, fontsize=10, color=INK)
ax.set_ylabel(AMPLITUDE, fontsize=10, color=INK)
ax.tick_params(axis="both", which="both", labelsize=8, colors=INK_SOFT)
ax.yaxis.grid(True, alpha=0.10, linewidth=0.8, color=INK)
ax.xaxis.grid(False)
sns.despine(ax=ax)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
