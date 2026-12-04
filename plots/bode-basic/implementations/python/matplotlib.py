""" anyplot.ai
bode-basic: Bode Plot for Frequency Response
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 86/100 | Updated: 2026-12-04
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — 8 hues, hybrid-v3 sort
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]  # main frequency response line — brand green
COLOR_GM = IMPRINT_PALETTE[2]  # gain margin annotation — blue
COLOR_PM = IMPRINT_PALETTE[3]  # phase margin annotation — ochre

# Constants
GAIN_REF_DB = 0  # gain crossover level: unity gain
PHASE_REF_DEG = -180  # stability limit of the phase

# Columns: set these to your table's column names
FREQUENCY = "Frequency (Hz)"  # role: frequency_hz
MAGNITUDE = "Magnitude (dB)"  # role: magnitude_db
PHASE = "Phase (°)"  # role: phase_deg

# Data: replace this block with your own table, for example df = pd.read_csv("response.csv")
# Third-order open-loop transfer function H(s) = K / ((s/w1 + 1)(s/w2 + 1)(s/w3 + 1)),
# three poles at 1, 10 and 80 Hz with gain K = 20
gain = 20
poles_rad = 2 * np.pi * np.array([1.0, 10.0, 80.0])
freq = np.logspace(-1, 3, 500)
response = gain / np.prod([(1j * 2 * np.pi * freq / p + 1) for p in poles_rad], axis=0)
df = pd.DataFrame(
    {FREQUENCY: freq, MAGNITUDE: 20 * np.log10(np.abs(response)), PHASE: np.degrees(np.unwrap(np.angle(response)))}
)

# Plot
frequency_hz = df[FREQUENCY].to_numpy()
magnitude_db = df[MAGNITUDE].to_numpy()
phase_deg = df[PHASE].to_numpy()

# Gain crossover: first sample before the magnitude crosses the reference level
gc_hits = np.where(np.diff(np.sign(magnitude_db - GAIN_REF_DB)) != 0)[0]
gain_crossover_freq = frequency_hz[gc_hits[0]] if len(gc_hits) else None
if gain_crossover_freq is not None:
    phase_at_gc = phase_deg[gc_hits[0]]
    phase_margin = phase_at_gc - PHASE_REF_DEG

# Phase crossover: first sample before the phase crosses the stability limit
pc_hits = np.where(np.diff(np.sign(phase_deg - PHASE_REF_DEG)) != 0)[0]
phase_crossover_freq = frequency_hz[pc_hits[0]] if len(pc_hits) else None
if phase_crossover_freq is not None:
    gain_at_pc = magnitude_db[pc_hits[0]]
    gain_margin = GAIN_REF_DB - gain_at_pc

title = "bode-basic · python · matplotlib · anyplot.ai"
title_n = len(title)
title_fontsize = max(8, round(12 * 67 / title_n)) if title_n > 67 else 12

fig, (ax_mag, ax_phase) = plt.subplots(
    2,
    1,
    figsize=(8, 4.5),
    dpi=400,
    sharex=True,
    facecolor=PAGE_BG,
    gridspec_kw={"height_ratios": [1, 1], "hspace": 0.08},
)
ax_mag.set_facecolor(PAGE_BG)
ax_phase.set_facecolor(PAGE_BG)

# Magnitude plot
ax_mag.semilogx(frequency_hz, magnitude_db, color=BRAND, linewidth=2.5)
ax_mag.axhline(y=GAIN_REF_DB, color=INK_MUTED, linewidth=1, linestyle="--", alpha=0.7)

if phase_crossover_freq is not None:
    ax_mag.vlines(phase_crossover_freq, gain_at_pc, GAIN_REF_DB, colors=COLOR_GM, linewidth=2)
    ax_mag.plot(phase_crossover_freq, gain_at_pc, "o", color=COLOR_GM, markersize=7, zorder=5)
    ax_mag.annotate(
        f"GM = {gain_margin:.1f} dB",
        xy=(phase_crossover_freq, (gain_at_pc + GAIN_REF_DB) / 2),
        xytext=(phase_crossover_freq * 3, (gain_at_pc + GAIN_REF_DB) / 2 + 8),
        fontsize=9,
        color=COLOR_GM,
        fontweight="bold",
        arrowprops={"arrowstyle": "->", "color": COLOR_GM, "lw": 1.5},
    )

# Phase plot
ax_phase.semilogx(frequency_hz, phase_deg, color=BRAND, linewidth=2.5)
ax_phase.axhline(y=PHASE_REF_DEG, color=INK_MUTED, linewidth=1, linestyle="--", alpha=0.7)

if gain_crossover_freq is not None:
    ax_phase.vlines(gain_crossover_freq, PHASE_REF_DEG, phase_at_gc, colors=COLOR_PM, linewidth=2)
    ax_phase.plot(gain_crossover_freq, phase_at_gc, "o", color=COLOR_PM, markersize=7, zorder=5)
    ax_phase.annotate(
        f"PM = {phase_margin:.1f}°",
        xy=(gain_crossover_freq, (PHASE_REF_DEG + phase_at_gc) / 2),
        xytext=(gain_crossover_freq * 6, (PHASE_REF_DEG + phase_at_gc) / 2 + 20),
        fontsize=9,
        color=COLOR_PM,
        fontweight="bold",
        arrowprops={"arrowstyle": "->", "color": COLOR_PM, "lw": 1.5},
    )

# Style — magnitude panel
ax_mag.set_ylabel(MAGNITUDE, fontsize=10, color=INK)
ax_mag.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK)
ax_mag.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)
ax_mag.spines["top"].set_visible(False)
ax_mag.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax_mag.spines[s].set_color(INK_SOFT)
ax_mag.yaxis.grid(True, alpha=0.2, linewidth=0.8, color=INK)
ax_mag.xaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)

# Style — phase panel
ax_phase.set_xlabel(FREQUENCY, fontsize=10, color=INK)
ax_phase.set_ylabel(PHASE, fontsize=10, color=INK)
ax_phase.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)
ax_phase.spines["top"].set_visible(False)
ax_phase.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax_phase.spines[s].set_color(INK_SOFT)
ax_phase.yaxis.grid(True, alpha=0.2, linewidth=0.8, color=INK)
ax_phase.xaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)
ax_phase.set_yticks(np.arange(np.floor(np.nanmin(phase_deg) / 45), np.ceil(np.nanmax(phase_deg) / 45) + 1) * 45)

# Save
fig.subplots_adjust(left=0.12, right=0.97, top=0.92, bottom=0.12)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
