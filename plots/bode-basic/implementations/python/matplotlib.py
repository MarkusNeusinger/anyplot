"""anyplot.ai
bode-basic: Bode Plot for Frequency Response
Library: matplotlib 3.11.0 | Python 3.13.14
Quality: pending | Updated: 2026-06-17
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
MAG_REF_DB = 0  # gain crossover: magnitude at which the loop gain is unity
PHASE_REF_DEG = -180  # phase crossover: the stability limit
PHASE_TICK_STEP = 45

# Columns: set these to your table's column names
FREQUENCY = "Frequency (Hz)"  # role: frequency_hz
MAGNITUDE = "Magnitude (dB)"  # role: magnitude_db
PHASE = "Phase (°)"  # role: phase_deg

# Data: replace this block with your own table, for example df = pd.read_csv("response.csv")
# Third-order open-loop transfer function H(s) = K / ((s/w1 + 1)(s/w2 + 1)(s/w3 + 1)),
# three poles at 1, 10 and 80 Hz with gain K = 20
K = 20
poles_rad = 2 * np.pi * np.array([1.0, 10.0, 80.0])
freq = np.logspace(-1, 3, 500)
H = K / np.prod([(1j * 2 * np.pi * freq / p + 1) for p in poles_rad], axis=0)
df = pd.DataFrame({FREQUENCY: freq, MAGNITUDE: 20 * np.log10(np.abs(H)), PHASE: np.degrees(np.unwrap(np.angle(H)))})

# Plot
frequency_hz = df[FREQUENCY].to_numpy()
magnitude_db = df[MAGNITUDE].to_numpy()
phase_deg = df[PHASE].to_numpy()

# Gain crossover (magnitude crosses the 0 dB line) and phase crossover (phase crosses -180)
gain_crossings = np.where(np.diff(np.sign(magnitude_db - MAG_REF_DB)) != 0)[0]
phase_crossings = np.where(np.diff(np.sign(phase_deg - PHASE_REF_DEG)) != 0)[0]
gain_crossover_freq = frequency_hz[gain_crossings[0]] if len(gain_crossings) else None
phase_crossover_freq = frequency_hz[phase_crossings[0]] if len(phase_crossings) else None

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

# Magnitude panel
ax_mag.semilogx(frequency_hz, magnitude_db, color=BRAND, linewidth=2.5)
ax_mag.axhline(y=MAG_REF_DB, color=INK_MUTED, linewidth=1, linestyle="--", alpha=0.7)

if phase_crossover_freq is not None:
    gain_at_pc = magnitude_db[phase_crossings[0]]
    gain_margin = MAG_REF_DB - gain_at_pc
    ax_mag.vlines(phase_crossover_freq, gain_at_pc, MAG_REF_DB, colors=COLOR_GM, linewidth=2)
    ax_mag.plot(phase_crossover_freq, gain_at_pc, "o", color=COLOR_GM, markersize=7, zorder=5)
    ax_mag.annotate(
        f"GM = {gain_margin:.1f} dB",
        xy=(phase_crossover_freq, gain_at_pc),
        xytext=(phase_crossover_freq * 3, gain_at_pc / 2 + 8),
        fontsize=9,
        color=COLOR_GM,
        fontweight="bold",
        arrowprops={"arrowstyle": "->", "color": COLOR_GM, "lw": 1.5},
    )

# Phase panel
ax_phase.semilogx(frequency_hz, phase_deg, color=BRAND, linewidth=2.5)
ax_phase.axhline(y=PHASE_REF_DEG, color=INK_MUTED, linewidth=1, linestyle="--", alpha=0.7)

if gain_crossover_freq is not None:
    phase_at_gc = phase_deg[gain_crossings[0]]
    phase_margin = phase_at_gc - PHASE_REF_DEG
    ax_phase.vlines(gain_crossover_freq, PHASE_REF_DEG, phase_at_gc, colors=COLOR_PM, linewidth=2)
    ax_phase.plot(gain_crossover_freq, phase_at_gc, "o", color=COLOR_PM, markersize=7, zorder=5)
    ax_phase.annotate(
        f"PM = {phase_margin:.1f}°",
        xy=(gain_crossover_freq, phase_at_gc),
        xytext=(gain_crossover_freq * 6, (PHASE_REF_DEG + phase_at_gc) / 2 + 20),
        fontsize=9,
        color=COLOR_PM,
        fontweight="bold",
        arrowprops={"arrowstyle": "->", "color": COLOR_PM, "lw": 1.5},
    )

# Style
ax_mag.set_ylabel(MAGNITUDE, fontsize=10, color=INK)
ax_mag.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK)
ax_phase.set_xlabel(FREQUENCY, fontsize=10, color=INK)
ax_phase.set_ylabel(PHASE, fontsize=10, color=INK)
for ax in (ax_mag, ax_phase):
    ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(INK_SOFT)
    ax.yaxis.grid(True, alpha=0.2, linewidth=0.8, color=INK)
    ax.xaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)
phase_top = np.ceil(np.nanmax(phase_deg) / PHASE_TICK_STEP) * PHASE_TICK_STEP
phase_bottom = np.floor(np.nanmin(phase_deg) / PHASE_TICK_STEP) * PHASE_TICK_STEP
ax_phase.set_yticks(np.arange(phase_top, phase_bottom - 1, -PHASE_TICK_STEP))

# Save
fig.subplots_adjust(left=0.12, right=0.97, top=0.93, bottom=0.12)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
