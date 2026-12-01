""" anyplot.ai
ecg-twelve-lead: ECG/EKG 12-Lead Waveform Display
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 82/100 | Updated: 2026-12-01
"""

import os

import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import numpy as np
import pandas as pd
import seaborn as sns
import seaborn.objects as so


# Theme-adaptive chrome (Imprint)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: the ECG trace is the single data series, so it takes the brand
# green (#009E73) - also the classic green-on-monitor cardiac look. The iconic ECG
# paper grid uses the matte-red medical/blood semantic anchor (#AE3030).
BRAND = "#009E73"
GRID_RED = "#AE3030"
grid_major_alpha = 0.50 if THEME == "light" else 0.60
grid_minor_alpha = 0.20 if THEME == "light" else 0.26

sns.set_theme(
    style="white",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "text.color": INK,
        "axes.labelcolor": INK,
        "xtick.color": INK_SOFT,
        "ytick.color": INK_SOFT,
    },
)

# Constants
Y_RANGE_MV = (-1.8, 2.0)  # vertical window of every strip (10 mm/mV paper)
CAL_MV = 1.0  # height of the calibration pulse

# Columns: set these to your table's column names
TIME = "Time (s)"  # role: time
LEAD_I = "I"  # role: lead_I
LEAD_II = "II"  # role: lead_II
LEAD_III = "III"  # role: lead_III
LEAD_AVR = "aVR"  # role: lead_aVR
LEAD_AVL = "aVL"  # role: lead_aVL
LEAD_AVF = "aVF"  # role: lead_aVF
LEAD_V = ["V1", "V2", "V3", "V4", "V5", "V6"]  # role: lead_V
V1, V2, V3, V4, V5, V6 = LEAD_V
LEAD_COLUMNS = [LEAD_I, LEAD_AVR, V1, V4, LEAD_II, LEAD_AVL, V2, V5, LEAD_III, LEAD_AVF, V3, V6]  # clinical 3x4 order
LEAD = "Lead"  # role: extra
VOLTAGE = "Voltage (mV)"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("ecg.csv")
# one row per sample, one column per lead (mV), synthetic normal sinus rhythm at 72 bpm
np.random.seed(42)
sampling_rate = 1000
time = np.arange(0, 10, 1 / sampling_rate)
rr_interval = 60.0 / 72
wave_centers = np.array([0.10, 0.22, 0.25, 0.28, 0.42])  # P, Q, R, S, T
wave_widths = np.array([0.012, 0.005, 0.008, 0.006, 0.025])

lead_gains = [  # P, Q, R, S, T amplitudes in mV, in the order of LEAD_COLUMNS
    [0.15, -0.08, 0.9, -0.15, 0.25],  # I
    [-0.15, 0.05, -0.5, 0.10, -0.25],  # aVR
    [0.10, -0.04, 0.3, -0.8, -0.15],  # V1
    [0.14, -0.08, 1.1, -0.25, 0.35],  # V4
    [0.20, -0.10, 1.2, -0.20, 0.35],  # II
    [0.05, -0.06, 0.5, -0.08, 0.12],  # aVL
    [0.12, -0.05, 0.5, -0.6, 0.20],  # V2
    [0.14, -0.08, 1.0, -0.18, 0.30],  # V5
    [0.08, -0.05, 0.6, -0.10, 0.15],  # III
    [0.12, -0.08, 0.8, -0.15, 0.22],  # aVF
    [0.12, -0.06, 0.8, -0.4, 0.30],  # V3
    [0.12, -0.06, 0.8, -0.12, 0.25],  # V6
]


def synth_ecg(t, gains):
    """Sum Gaussian P-Q-R-S-T waves across every beat in the window, add fine noise."""
    signal = np.zeros_like(t)
    for beat_start in np.arange(0, t[-1] + rr_interval, rr_interval):
        dt = t[:, None] - beat_start - wave_centers
        signal += (np.array(gains) * np.exp(-(dt**2) / (2 * wave_widths**2))).sum(axis=1)
    return signal + np.random.normal(0, 0.01, len(t))


df = pd.DataFrame(
    {TIME: time, **{lead: synth_ecg(time, gains) for lead, gains in zip(LEAD_COLUMNS, lead_gains, strict=False)}}
)

# Plot: reads only df and the constants above
rhythm_s = df[TIME].max()
strip_s = rhythm_s / 4  # four panel columns per record
rhythm_lead = LEAD_COLUMNS[4]  # lead II
leads_long = df[df[TIME] <= strip_s].melt(id_vars=TIME, value_vars=LEAD_COLUMNS, var_name=LEAD, value_name=VOLTAGE)
leads_long[LEAD] = pd.Categorical(leads_long[LEAD], categories=LEAD_COLUMNS, ordered=True)


def style_ecg_grid(ax, xmax, x_major, x_minor):
    """Render an axis as standard ECG paper: major/minor red grid, no ticks, framed."""
    ax.set_xlim(0, xmax)
    ax.set_ylim(*Y_RANGE_MV)
    ax.set_title("")
    ax.xaxis.set_major_locator(ticker.MultipleLocator(x_major))
    ax.xaxis.set_minor_locator(ticker.MultipleLocator(x_minor))
    ax.yaxis.set_major_locator(ticker.MultipleLocator(0.5))
    ax.yaxis.set_minor_locator(ticker.MultipleLocator(0.1))
    ax.grid(which="major", color=GRID_RED, alpha=grid_major_alpha, linewidth=0.5)
    ax.grid(which="minor", color=GRID_RED, alpha=grid_minor_alpha, linewidth=0.3)
    ax.set_facecolor(PAGE_BG)
    ax.set_xticklabels([])
    ax.set_yticklabels([])
    ax.set_xlabel("")
    ax.set_ylabel("")
    ax.tick_params(axis="both", which="both", length=0)
    for spine in ax.spines.values():
        spine.set_color(GRID_RED)
        spine.set_alpha(grid_major_alpha)
        spine.set_linewidth(0.6)


# Exact 3200x1800 canvas; an outer gridspec carves a 3x4 facet block and a
# full-width rhythm strip into two subfigures, each drawn by the seaborn objects API.
fig = plt.figure(figsize=(8, 4.5), dpi=400)
fig.set_facecolor(PAGE_BG)
outer = fig.add_gridspec(2, 1, height_ratios=[3.05, 1.0], left=0.025, right=0.99, top=0.905, bottom=0.075, hspace=0.10)
sf_leads = fig.add_subfigure(outer[0])
sf_rhythm = fig.add_subfigure(outer[1])
sf_leads.set_facecolor(PAGE_BG)
sf_rhythm.set_facecolor(PAGE_BG)

# 12 leads as a native seaborn facet grid via the objects interface.
(
    so.Plot(leads_long, x=TIME, y=VOLTAGE)
    .facet(col=LEAD, order=LEAD_COLUMNS, wrap=4)
    .add(so.Line(color=BRAND, linewidth=0.9))
    .limit(x=(0, strip_s), y=Y_RANGE_MV)
    .label(x="", y="", title="")
    .share(x=True, y=True)
    .on(sf_leads)
    .plot()
)

label_bbox = {"boxstyle": "square,pad=0.18", "facecolor": PAGE_BG, "edgecolor": "none", "alpha": 0.75}
sf_leads.subplots_adjust(wspace=0.05, hspace=0.16)
for ax, lead in zip(sf_leads.axes, LEAD_COLUMNS, strict=True):
    style_ecg_grid(ax, strip_s, strip_s / 12.5, strip_s / 62.5)
    ax.text(
        0.03,
        0.94,
        lead,
        transform=ax.transAxes,
        fontsize=10,
        fontweight="bold",
        color=INK,
        va="top",
        zorder=10,
        bbox=label_bbox,
    )

# 1 mV calibration pulse in the first panel, parked low-left clear of the trace.
cal_ax = sf_leads.axes[0]
cal_x0, cal_w = 0.016 * strip_s, 0.04 * strip_s
cal_base = Y_RANGE_MV[0] + 0.35
cal_ax.plot(
    [cal_x0, cal_x0, cal_x0 + cal_w, cal_x0 + cal_w],
    [cal_base, cal_base + CAL_MV, cal_base + CAL_MV, cal_base],
    color=INK,
    linewidth=1.2,
    zorder=8,
)
cal_ax.text(
    cal_x0 + cal_w + 0.03 * strip_s, cal_base + CAL_MV / 2, "1 mV", fontsize=9, ha="left", va="center", color=INK_SOFT
)

# Rhythm strip - Lead II running across the full width, also drawn by the objects API.
ax_rhythm = sf_rhythm.subplots()
(
    so.Plot(df, x=TIME, y=rhythm_lead)
    .add(so.Line(color=BRAND, linewidth=0.8))
    .limit(x=(0, rhythm_s), y=Y_RANGE_MV)
    .label(x="", y="")
    .on(ax_rhythm)
    .plot()
)
style_ecg_grid(ax_rhythm, rhythm_s, rhythm_s / 10, rhythm_s / 50)
ax_rhythm.text(
    0.006,
    0.92,
    "II  ·  rhythm strip",
    transform=ax_rhythm.transAxes,
    fontsize=10,
    fontweight="bold",
    color=INK,
    va="top",
    zorder=10,
    bbox=label_bbox,
)

# Title and scale footer
fig.suptitle("ecg-twelve-lead · python · seaborn · anyplot.ai", fontsize=14, fontweight="medium", color=INK, y=0.965)
ax_rhythm.text(
    0.995,
    0.05,
    "25 mm/s   ·   10 mm/mV",
    transform=ax_rhythm.transAxes,
    fontsize=10,
    ha="right",
    va="bottom",
    color=INK_SOFT,
    zorder=10,
    bbox=label_bbox,
)

# Save - exact 3200x1800 (8x4.5 in @ 400 dpi); no bbox_inches so canvas stays on target
fig.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
