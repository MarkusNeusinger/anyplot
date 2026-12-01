"""anyplot.ai
ecg-twelve-lead: ECG/EKG 12-Lead Waveform Display
Library: matplotlib 3.11.0 | Python 3.13.14
Quality: pending | Updated: 2026-06-17
"""

import os

import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import numpy as np
import pandas as pd


# Theme-adaptive chrome (Imprint palette + theme tokens)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: position 1 (brand green) is the ECG trace, the classic cardiac-monitor hue
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
# ECG paper grid: domain-standard red ruling, dialed for each surface
GRID_MINOR = "#ECB7AD" if THEME == "light" else "#3E2A27"
GRID_MAJOR = "#D9907F" if THEME == "light" else "#5E3D37"

# Constants: ECG paper standard (25 mm/s, 10 mm/mV)
MAJOR_S, MINOR_S = 0.2, 0.04  # 5 mm and 1 mm of paper along time
MAJOR_MV, MINOR_MV = 0.5, 0.1  # 5 mm and 1 mm of paper along voltage
STRIP_SHARE = 0.25  # share of the recording shown in each of the 12 lead panels (2.5 s of 10 s)
CAL_MV, CAL_S = 1.0, 0.2  # calibration pulse: 1 mV tall, 5 mm wide
Y_MIN, Y_MAX = -1.5, 1.8  # voltage window of every strip, in mV

# Columns: set these to your table's column names
TIME = "time"  # role: time
LEAD_I = "lead_I"  # role: lead_I
LEAD_II = "lead_II"  # role: lead_II
LEAD_III = "lead_III"  # role: lead_III
LEAD_AVR = "lead_aVR"  # role: lead_aVR
LEAD_AVL = "lead_aVL"  # role: lead_aVL
LEAD_AVF = "lead_aVF"  # role: lead_aVF
LEAD_V = ["lead_V1", "lead_V2", "lead_V3", "lead_V4", "lead_V5", "lead_V6"]  # role: lead_V

# Data: replace this block with your own table, for example df = pd.read_csv("ecg.csv")
# Synthetic normal sinus rhythm: 10 s at 1000 Hz, a Gaussian P-QRS-T model per beat
np.random.seed(42)
sampling_rate = 1000
t = np.arange(10 * sampling_rate) / sampling_rate
beat_period = 0.8  # ~75 bpm
# Beat parameters: (amplitude mV, center within beat s, width s)
wave_params = [
    (0.15, 0.16, 0.025),  # P wave
    (-0.10, 0.24, 0.008),  # Q wave
    (1.00, 0.26, 0.012),  # R wave
    (-0.20, 0.28, 0.008),  # S wave
    (0.25, 0.40, 0.040),  # T wave
]
template = np.zeros_like(t)
for beat in range(int(np.ceil(t[-1] / beat_period)) + 1):
    for amp, center, width in wave_params:
        template += amp * np.exp(-((t - beat * beat_period - center) ** 2) / (2 * width**2))
template += 0.02 * np.sin(2 * np.pi * 0.3 * t) + np.random.normal(0, 0.01, len(t))
# Lead-specific scaling, negative where the lead looks at the heart from the opposite side
lead_scale = {
    LEAD_I: 0.8,
    LEAD_II: 1.0,
    LEAD_III: 0.6,
    LEAD_AVR: -0.7,
    LEAD_AVL: 0.4,
    LEAD_AVF: 0.8,
    "lead_V1": -0.5,
    "lead_V2": 0.9,
    "lead_V3": 1.1,
    "lead_V4": 1.2,
    "lead_V5": 1.0,
    "lead_V6": 0.8,
}
df = pd.DataFrame(
    {TIME: t} | {lead: template * scale + np.random.normal(0, 0.005, len(t)) for lead, scale in lead_scale.items()}
)

# Plot: reads only df and the constants above
# Standard clinical 3x4 layout, one row per line of the printout
layout = [
    [LEAD_I, LEAD_AVR, LEAD_V[0], LEAD_V[3]],
    [LEAD_II, LEAD_AVL, LEAD_V[1], LEAD_V[4]],
    [LEAD_III, LEAD_AVF, LEAD_V[2], LEAD_V[5]],
]
sample_dt = df[TIME].diff().median()
strip = df[TIME] < df[TIME].min() + STRIP_SHARE * (df[TIME].max() - df[TIME].min())
label_box = {"boxstyle": "square,pad=0.15", "facecolor": PAGE_BG, "edgecolor": "none", "alpha": 0.85}

fig = plt.figure(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
gs = fig.add_gridspec(4, 4, hspace=0.10, wspace=0.06, left=0.025, right=0.99, top=0.90, bottom=0.04)

# Each panel: (axes, lead column, rows shown, label text, label x position in axes fractions)
panels = [
    (fig.add_subplot(gs[r, c]), lead, strip, lead.removeprefix("lead_"), 0.025)
    for r, row in enumerate(layout)
    for c, lead in enumerate(row)
]
panels.append((fig.add_subplot(gs[3, :]), LEAD_II, df[TIME] == df[TIME], "II (rhythm)", 0.004))

for ax, lead, rows, label, label_x in panels:
    shown = df[rows]
    ax.set_facecolor(PAGE_BG)
    ax.set_xlim(shown[TIME].min(), shown[TIME].max() + sample_dt)
    ax.set_ylim(Y_MIN, Y_MAX)

    # ECG paper via the native tick/grid system: major every 5 mm, minor every 1 mm
    ax.xaxis.set_major_locator(ticker.MultipleLocator(MAJOR_S))
    ax.yaxis.set_major_locator(ticker.MultipleLocator(MAJOR_MV))
    ax.xaxis.set_minor_locator(ticker.MultipleLocator(MINOR_S))
    ax.yaxis.set_minor_locator(ticker.MultipleLocator(MINOR_MV))
    ax.grid(which="minor", color=GRID_MINOR, linewidth=0.35)
    ax.grid(which="major", color=GRID_MAJOR, linewidth=0.7)
    ax.set_xticklabels([])
    ax.set_yticklabels([])
    ax.tick_params(axis="both", which="both", length=0)
    for spine in ax.spines.values():
        spine.set_linewidth(0.5)
        spine.set_color(GRID_MAJOR)

    ax.plot(shown[TIME], shown[lead], color=IMPRINT_PALETTE[0], linewidth=1.4)
    ax.text(
        label_x,
        0.94,
        label,
        transform=ax.transAxes,
        fontsize=11,
        fontweight="bold",
        color=INK,
        va="top",
        bbox=label_box,
    )

# Rhythm strip extras: 1 mV calibration pulse one minor cell in from the edge, and heart-rate note
ax_rhythm = panels[-1][0]
cal_x = MINOR_S
cal_y = Y_MIN + 3 * MAJOR_MV * 0.2
ax_rhythm.plot(
    [cal_x, cal_x, cal_x + CAL_S, cal_x + CAL_S],
    [cal_y, cal_y + CAL_MV, cal_y + CAL_MV, cal_y],
    color=INK,
    linewidth=1.6,
)
ax_rhythm.text(
    cal_x + CAL_S + MINOR_S,
    cal_y + CAL_MV / 2,
    "1 mV",
    fontsize=10,
    ha="left",
    va="center",
    color=INK_SOFT,
    fontweight="medium",
)
r_wave = df[LEAD_II] > 0.5 * df[LEAD_II].max()  # QRS samples; each rising edge is one beat
beat_times = df[TIME][r_wave & ~r_wave.shift(fill_value=False)]
bpm = round(60 / beat_times.diff().median())
ax_rhythm.text(
    0.996,
    0.94,
    f"HR: ~{bpm} bpm",
    transform=ax_rhythm.transAxes,
    fontsize=10,
    ha="right",
    va="top",
    color=INK_MUTED,
    fontstyle="italic",
)

# Title + metadata
fig.suptitle(
    "ecg-twelve-lead · python · matplotlib · anyplot.ai",
    fontsize=12,
    fontweight="medium",
    x=0.025,
    y=0.965,
    ha="left",
    color=INK,
)
fig.text(0.99, 0.962, "25 mm/s · 10 mm/mV · Normal Sinus Rhythm", fontsize=10, ha="right", va="top", color=INK_SOFT)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
