""" anyplot.ai
spectrum-nmr: NMR Spectrum (Nuclear Magnetic Resonance)
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 88/100 | Updated: 2026-11-30
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — canonical order, first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Seaborn theme — warm off-white / near-black surfaces, serif font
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
        "font.family": "serif",
    },
)

# Constants
LABEL_LIFT = 0.12  # annotation text sits this share of the tallest signal above its signal's peak

# Columns: set these to your table's column names
CHEMICAL_SHIFT = "Chemical Shift (ppm)"  # role: chemical_shift
INTENSITY = "Intensity"  # role: intensity
SIGNAL = "Peak Assignment"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("spectrum.csv")
# Synthetic 1H NMR spectrum of ethanol (Lorentzian peak shapes)
np.random.seed(42)
ppm = np.linspace(-0.5, 5.5, 6000)
width = 0.012
spectrum = np.zeros_like(ppm)

# TMS reference at 0 ppm
w_tms = 0.01
spectrum += 0.4 * w_tms**2 / ((ppm - 0.0) ** 2 + w_tms**2)

# CH3 triplet at 1.18 ppm (1:2:1 ratio, J = 0.07 ppm)
j_ch3 = 0.07
spectrum += 0.5 * width**2 / ((ppm - (1.18 - j_ch3)) ** 2 + width**2)
spectrum += 1.0 * width**2 / ((ppm - 1.18) ** 2 + width**2)
spectrum += 0.5 * width**2 / ((ppm - (1.18 + j_ch3)) ** 2 + width**2)

# CH2 quartet at 3.69 ppm (1:3:3:1 ratio, J = 0.07 ppm)
j_ch2 = 0.07
spectrum += 0.25 * width**2 / ((ppm - (3.69 - 1.5 * j_ch2)) ** 2 + width**2)
spectrum += 0.75 * width**2 / ((ppm - (3.69 - 0.5 * j_ch2)) ** 2 + width**2)
spectrum += 0.75 * width**2 / ((ppm - (3.69 + 0.5 * j_ch2)) ** 2 + width**2)
spectrum += 0.25 * width**2 / ((ppm - (3.69 + 1.5 * j_ch2)) ** 2 + width**2)

# OH singlet at 2.61 ppm (slightly broad due to proton exchange)
w_oh = 0.025
spectrum += 0.35 * w_oh**2 / ((ppm - 2.61) ** 2 + w_oh**2)

spectrum += np.random.normal(0, 0.003, len(ppm))
spectrum = np.clip(spectrum, 0, None)

# Signal assignment per region; the baseline stays unassigned (NaN)
regions = [
    ((ppm >= 3.5) & (ppm <= 3.9), "CH₂ quartet"),
    ((ppm >= 2.4) & (ppm <= 2.8), "OH singlet"),
    ((ppm >= 1.0) & (ppm <= 1.4), "CH₃ triplet"),
    ((ppm >= -0.1) & (ppm <= 0.1), "TMS"),
]
signal = pd.Series(np.nan, index=range(len(ppm)), dtype=object)
for mask, name in regions:
    signal[mask] = name

df = pd.DataFrame({CHEMICAL_SHIFT: ppm, INTENSITY: spectrum, SIGNAL: signal})

# Plot: reads only df and the constants above
is_signal = df[SIGNAL].notna()
baseline = df[~is_signal]
signals = df[is_signal]

# Signals in reading order of the reversed axis: highest ppm first
signal_order = list(signals.groupby(SIGNAL)[CHEMICAL_SHIFT].mean().sort_values(ascending=False).index)
colors = [IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i in range(len(signal_order))]

# Each signal's center (intensity-weighted ppm), its trace height there, and its tallest line
peaks = []
for name in signal_order:
    part = signals[signals[SIGNAL] == name]
    center = np.average(part[CHEMICAL_SHIFT], weights=part[INTENSITY])
    peaks.append((name, center, np.interp(center, part[CHEMICAL_SHIFT], part[INTENSITY]), part[INTENSITY].max()))
max_intensity = df[INTENSITY].max()

# 3200×1800 px canvas (figsize=(8,4.5) × dpi=400)
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Baseline (thin, muted — plotted separately)
sns.lineplot(data=baseline, x=CHEMICAL_SHIFT, y=INTENSITY, color=INK_SOFT, linewidth=0.6, ax=ax, legend=False)

# Signal peaks — single hue-based lineplot (idiomatic seaborn)
sns.lineplot(
    data=signals,
    x=CHEMICAL_SHIFT,
    y=INTENSITY,
    hue=SIGNAL,
    hue_order=signal_order,
    palette=colors,
    linewidth=2.2,
    ax=ax,
)

# Rug marks at peak centers (distinctive seaborn feature)
sns.rugplot(
    data=pd.DataFrame({CHEMICAL_SHIFT: [center for _, center, _, _ in peaks]}),
    x=CHEMICAL_SHIFT,
    height=0.04,
    linewidth=1.8,
    color=INK_SOFT,
    ax=ax,
)

# Semi-transparent fill under each peak region
for name, color in zip(signal_order, colors, strict=True):
    part = signals[signals[SIGNAL] == name]
    ax.fill_between(part[CHEMICAL_SHIFT], part[INTENSITY], alpha=0.12, color=color)

# NMR convention: high ppm on the left
ax.set_xlim(df[CHEMICAL_SHIFT].max(), df[CHEMICAL_SHIFT].min())

# Peak annotations with color-matched connectors; the connector starts at the text's bottom edge
for (name, center, height, top), color in zip(peaks, colors, strict=True):
    ax.annotate(
        f"{name.split()[0]} · {round(center, 2) + 0.0:.2f} ppm",
        xy=(center, height),
        xytext=(center, top + max_intensity * LABEL_LIFT),
        fontsize=9,
        fontweight="medium",
        ha="center",
        va="bottom",
        color=color,
        arrowprops={"arrowstyle": "-", "color": color, "lw": 0.8, "relpos": (0.5, 0)},
    )

# Style
title = "¹H NMR Spectrum of Ethanol · spectrum-nmr · python · seaborn · anyplot.ai"
title_n = len(title)
title_fs = max(8, round(12 * 67 / title_n)) if title_n > 67 else 12

ax.set_title(title, fontsize=title_fs, fontweight="semibold", pad=10, color=INK)
ax.set_xlabel(CHEMICAL_SHIFT, fontsize=10, color=INK)
ax.set_ylabel(INTENSITY, fontsize=10, color=INK)
ax.set_yticks([])
ax.set_ylim(-0.02, max_intensity * 1.55)
ax.tick_params(axis="x", labelsize=8, colors=INK_SOFT)

# Legend
legend = ax.legend(
    loc="upper right",
    fontsize=8,
    frameon=True,
    framealpha=0.92,
    edgecolor=INK_SOFT,
    facecolor=ELEVATED_BG,
    title=SIGNAL,
    title_fontsize=8,
)
legend.get_title().set_fontweight("semibold")
legend.get_title().set_color(INK)
for text in legend.get_texts():
    text.set_color(INK_SOFT)

sns.despine(ax=ax, left=True)

# Save — bbox_inches omitted so canvas stays exactly figsize × dpi = 3200 × 1800 px
fig.subplots_adjust(top=0.88, bottom=0.13, left=0.06, right=0.97)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
