""" anyplot.ai
bode-basic: Bode Plot for Frequency Response
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-01
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.ticker import MultipleLocator


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — canonical order, first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
LINE_COLOR = IMPRINT_PALETTE[0]  # brand green — frequency response line
GM_COLOR = IMPRINT_PALETTE[2]  # blue — gain margin
PM_COLOR = IMPRINT_PALETTE[3]  # ochre — phase margin

sns.set_theme(
    context="notebook",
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
    },
)

# Constants
GAIN_REF_DB = 0  # the 0 dB line of the magnitude panel
PHASE_REF_DEG = -180  # the phase level that defines the phase margin

# Columns: set these to your table's column names
FREQUENCY = "Frequency (Hz)"  # role: frequency_hz
MAGNITUDE = "Magnitude (dB)"  # role: magnitude_db
PHASE = "Phase (°)"  # role: phase_deg

# Data: replace this block with your own table, for example df = pd.read_csv("response.csv")
# Type-1 open-loop transfer function: H(s) = K·p1·p2 / (s·(s+p1)·(s+p2))
K = 40.0
p1 = 2 * np.pi * 5  # pole at 5 Hz
p2 = 2 * np.pi * 50  # pole at 50 Hz
frequency_hz = np.logspace(-1, 3, 600)
s = 2j * np.pi * frequency_hz
H = K * p1 * p2 / (s * (s + p1) * (s + p2))
df = pd.DataFrame(
    {FREQUENCY: frequency_hz, MAGNITUDE: 20 * np.log10(np.abs(H)), PHASE: np.degrees(np.unwrap(np.angle(H)))}
)

# Plot: reads only df and the constants above
frequency_hz = df[FREQUENCY].to_numpy()
magnitude_db = df[MAGNITUDE].to_numpy()
phase_deg = df[PHASE].to_numpy()


def crossing(y, level):
    """Frequency (log-interpolated) where y first crosses level, and the fraction/index of that interval."""
    shifted = y - level
    hits = np.where(np.diff(np.sign(shifted)) != 0)[0]
    if len(hits) == 0:
        return None
    idx = hits[0]
    frac = -shifted[idx] / (shifted[idx + 1] - shifted[idx])
    freq = frequency_hz[idx] * (frequency_hz[idx + 1] / frequency_hz[idx]) ** frac
    return freq, idx, frac


# Gain crossover — magnitude crosses 0 dB (interpolated)
gain_cross = crossing(magnitude_db, GAIN_REF_DB)
# Phase crossover — phase crosses −180° (interpolated)
phase_cross = crossing(phase_deg, PHASE_REF_DEG)

# Long-form table for seaborn faceting
long_df = df.melt(id_vars=FREQUENCY, value_vars=[MAGNITUDE, PHASE], var_name="panel", value_name="value")

# FacetGrid — idiomatic seaborn dual-panel layout
g = sns.FacetGrid(
    long_df, row="panel", height=2.25, aspect=8 / 2.25, sharex=True, sharey=False, gridspec_kws={"hspace": 0.25}
)
g.map_dataframe(sns.lineplot, x=FREQUENCY, y="value", color=LINE_COLOR, linewidth=2.5)
g.figure.set_dpi(400)
g.figure.set_facecolor(PAGE_BG)

ax_mag = g.axes[0, 0]
ax_phase = g.axes[1, 0]

g.set_titles("")
g.set_axis_labels("", "")

for ax in g.axes.flat:
    ax.set_xscale("log")
    ax.set_facecolor(PAGE_BG)

# Reference lines at 0 dB and −180°
ax_mag.axhline(GAIN_REF_DB, color=INK_SOFT, linewidth=1.0, linestyle="--", alpha=0.6)
ax_phase.axhline(PHASE_REF_DEG, color=INK_SOFT, linewidth=1.0, linestyle="--", alpha=0.6)

# Stability margins are drawn only where the response has both crossovers
if gain_cross and phase_cross:
    gain_cross_freq, idx, frac = gain_cross
    phase_at_gain_cross = phase_deg[idx] + frac * (phase_deg[idx + 1] - phase_deg[idx])
    phase_margin = phase_at_gain_cross - PHASE_REF_DEG
    phase_cross_freq, idx, frac = phase_cross
    mag_at_phase_cross = magnitude_db[idx] + frac * (magnitude_db[idx + 1] - magnitude_db[idx])
    gain_margin = GAIN_REF_DB - mag_at_phase_cross

    # Crossover vertical markers tying both panels together
    for ax in [ax_mag, ax_phase]:
        ax.axvline(gain_cross_freq, color=PM_COLOR, linewidth=0.9, linestyle=":", alpha=0.45)
        ax.axvline(phase_cross_freq, color=GM_COLOR, linewidth=0.9, linestyle=":", alpha=0.45)

    # Gain margin — markers and annotation in the magnitude panel
    ax_mag.vlines(phase_cross_freq, mag_at_phase_cross, GAIN_REF_DB, color=GM_COLOR, linewidth=2.0, alpha=0.85)
    ax_mag.plot(phase_cross_freq, mag_at_phase_cross, "o", color=GM_COLOR, markersize=7, zorder=5)
    ax_mag.plot(phase_cross_freq, GAIN_REF_DB, "o", color=GM_COLOR, markersize=7, zorder=5)
    gm_mid_y = (mag_at_phase_cross + GAIN_REF_DB) / 2
    ax_mag.annotate(
        f"GM\n{gain_margin:.1f} dB",
        xy=(phase_cross_freq, gm_mid_y),
        xytext=(phase_cross_freq * 6, gm_mid_y + 14),
        fontsize=9,
        fontweight="bold",
        multialignment="center",
        color=GM_COLOR,
        arrowprops={"arrowstyle": "->", "color": GM_COLOR, "lw": 1.4},
        bbox={"boxstyle": "round,pad=0.4", "fc": ELEVATED_BG, "ec": GM_COLOR, "alpha": 0.92, "lw": 1.5},
    )

    # Phase margin — markers and annotation in the phase panel
    ax_phase.vlines(gain_cross_freq, PHASE_REF_DEG, phase_at_gain_cross, color=PM_COLOR, linewidth=2.0, alpha=0.85)
    ax_phase.plot(gain_cross_freq, phase_at_gain_cross, "o", color=PM_COLOR, markersize=7, zorder=5)
    ax_phase.plot(gain_cross_freq, PHASE_REF_DEG, "o", color=PM_COLOR, markersize=7, zorder=5)
    pm_mid_y = (phase_at_gain_cross + PHASE_REF_DEG) / 2
    ax_phase.annotate(
        f"PM\n{phase_margin:.1f}°",
        xy=(gain_cross_freq, pm_mid_y),
        xytext=(gain_cross_freq * 5, pm_mid_y + 20),
        fontsize=9,
        fontweight="bold",
        multialignment="center",
        color=PM_COLOR,
        arrowprops={"arrowstyle": "->", "color": PM_COLOR, "lw": 1.4},
        bbox={"boxstyle": "round,pad=0.4", "fc": ELEVATED_BG, "ec": PM_COLOR, "alpha": 0.92, "lw": 1.5},
    )

# Title — length check for fontsize scaling (baseline 67 chars)
title = "bode-basic · python · seaborn · anyplot.ai"
title_fs = round(12 * (67 / len(title))) if len(title) > 67 else 12

ax_mag.set_title(title, fontsize=title_fs, fontweight="medium", pad=10, color=INK)
ax_mag.set_ylabel(MAGNITUDE, fontsize=10, color=INK)
ax_mag.tick_params(axis="both", labelsize=8)

ax_phase.set_xlabel(FREQUENCY, fontsize=10, color=INK)
ax_phase.set_ylabel(PHASE, fontsize=10, color=INK)
ax_phase.tick_params(axis="both", labelsize=8)
ax_phase.yaxis.set_major_locator(MultipleLocator(45))

# Spine removal — offset=8 adds the characteristic seaborn axis-spine gap
sns.despine(ax=ax_mag, offset=8)
sns.despine(ax=ax_phase, offset=8)
for ax in [ax_mag, ax_phase]:
    for spine in ax.spines.values():
        spine.set_color(INK_SOFT)

# Grid — subtle, both axes for frequency response charts
for ax in [ax_mag, ax_phase]:
    ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)
    ax.xaxis.grid(True, alpha=0.12, linewidth=0.5, color=INK)

# Canvas — exactly 3200×1800 px (8 in × 4.5 in @ dpi=400)
g.figure.set_size_inches(8, 4.5)
g.figure.subplots_adjust(left=0.12, right=0.97, top=0.91, bottom=0.14, hspace=0.3)

# Save — no bbox_inches='tight' to preserve exact canvas dimensions
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
