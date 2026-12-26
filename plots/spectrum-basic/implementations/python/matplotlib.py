""" anyplot.ai
spectrum-basic: Frequency Spectrum Plot
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 84/100 | Updated: 2026-12-26
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.signal import find_peaks


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette, canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
N_PEAKS = 5  # number of dominant components to annotate

# Columns
FREQUENCY = "Frequency (Hz)"  # role: frequency
LEVEL = "Sound level (dBFS)"  # role: amplitude

# Data: replace this block with your own table, for example df = pd.read_csv("spectrum.csv")
# One second of an invented church bell, strike note C4: 1,201 bins of 1 Hz, 0 to 1,200 Hz
rng = np.random.default_rng(42)
freq = np.arange(1201.0)
floor_db = -90 + rng.normal(0, 1.8, freq.size)  # broadband floor near -90 dBFS
partials = {  # frequency (Hz): level (dBFS); the strike note and its partials, then weaker ones
    131: -24,
    262: -14,
    314: -30,
    392: -20,
    523: -34,
    659: -52,
    785: -60,
    1047: -68,
}
power = 10 ** (floor_db / 10)
for f0, level in partials.items():
    power += 10 ** (level / 10) * np.exp(-0.5 * ((freq - f0) / 1.1) ** 2)
df = pd.DataFrame({FREQUENCY: freq, LEVEL: 10 * np.log10(power)})

# Plot
x = df[FREQUENCY].to_numpy()
y = df[LEVEL].to_numpy()

# Dominant components: the highest prominent local maxima, at least a few bins apart
found, _ = find_peaks(y, prominence=15, distance=max(1, len(y) // 60))
peak_idx = np.sort(found[np.argsort(y[found])[::-1][:N_PEAKS]])

y_top = np.nanmax(y) + 12
y_bottom = np.nanmin(y) - 5

title = "Sound of a Church Bell · spectrum-basic · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

ax.plot(x, y, linewidth=1.5, color=IMPRINT_PALETTE[0], alpha=0.9)
ax.fill_between(x, y, y_bottom, alpha=0.25, color=IMPRINT_PALETTE[0])

ax.scatter(x[peak_idx], y[peak_idx], s=60, color=IMPRINT_PALETTE[1], zorder=5, edgecolors=PAGE_BG, linewidth=0.8)
for i in peak_idx:
    ax.annotate(
        f"{x[i]:.0f} Hz",
        xy=(x[i], y[i]),
        xytext=(0, 8),
        textcoords="offset points",
        ha="center",
        va="bottom",
        fontsize=8,
        fontweight="bold",
        color=INK,
        bbox={"facecolor": ELEVATED_BG, "edgecolor": INK_SOFT, "alpha": 0.9, "boxstyle": "round,pad=0.25"},
    )

# Style
ax.set_xlabel(FREQUENCY, fontsize=10, color=INK)
ax.set_ylabel(LEVEL, fontsize=10, color=INK)
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)

ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)

ax.grid(True, alpha=0.1, linewidth=0.8, color=INK)

ax.set_xlim(np.nanmin(x), np.nanmax(x))
ax.set_ylim(y_bottom, y_top)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
