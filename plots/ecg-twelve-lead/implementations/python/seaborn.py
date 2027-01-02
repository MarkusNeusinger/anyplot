""" anyplot.ai
ecg-twelve-lead: ECG/EKG 12-Lead Waveform Display
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 87/100 | Updated: 2027-01-02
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
Y_RANGE_MV = (-1.7, 1.7)  # vertical window of every strip
CAL_MV = 1.0  # height of the calibration pulse
CAL_S = 0.2  # width of the calibration pulse: 5 mm at 25 mm/s
CELL_S, CELL_MV = 0.04, 0.1  # one 1 mm paper cell: 0.04 s at 25 mm/s, 0.1 mV at 10 mm/mV
BOLD_EVERY = 5  # a bold line every 5 mm: 0.2 s and 0.5 mV
PAPER_SHARE = 0.90  # width of the paper block as a share of the page
CANVAS_PX = (3200, 1800)
DPI = 400
MARGIN_PX = (150, 30, 50)  # above the leads (title), between leads and rhythm strip, below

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
first_r = 0.48  # time of the first R peak in s
pr_s, qrs_s, qt_s = 0.16, 0.09, 0.37  # PR interval, QRS duration, QT interval
wave_widths = np.array([0.022, 0.007, 0.010, 0.009, 0.040])  # Gaussian sigma of P, Q, R, S, T in s
qrs_onset = -0.45 * qrs_s  # relative to the R peak
wave_offsets = np.array(  # P, Q, R, S, T centres relative to the R peak, from the three intervals
    [
        qrs_onset - pr_s + 2 * wave_widths[0],
        qrs_onset + 2 * wave_widths[1],
        0.0,
        qrs_onset + qrs_s - 2 * wave_widths[3],
        qrs_onset + qt_s - 2 * wave_widths[4],
    ]
)

lead_gains = {  # P, Q, R, S, T amplitudes in mV of the six independently measured leads
    LEAD_I: [0.15, -0.08, 0.9, -0.12, 0.25],
    LEAD_II: [0.20, -0.10, 1.2, -0.18, 0.35],
    V1: [0.10, -0.04, 0.3, -1.0, -0.15],
    V2: [0.12, -0.05, 0.4, -1.15, 0.20],
    V3: [0.12, -0.06, 0.8, -0.8, 0.30],
    V4: [0.14, -0.08, 1.1, -0.45, 0.35],
    V5: [0.14, -0.08, 1.2, -0.25, 0.30],
    V6: [0.12, -0.06, 0.9, -0.1, 0.25],
}


def synth_ecg(t, gains):
    """Sum Gaussian P-Q-R-S-T waves across every beat in the window, add fine noise."""
    signal = np.zeros_like(t)
    for r_peak in np.arange(first_r, t[-1] + 0.3, rr_interval):
        dt = t[:, None] - r_peak - wave_offsets
        signal += (np.array(gains) * np.exp(-(dt**2) / (2 * wave_widths**2))).sum(axis=1)
    return signal + np.random.normal(0, 0.01, len(t))


measured = {lead: synth_ecg(time, gains) for lead, gains in lead_gains.items()}
lead_i, lead_ii = measured[LEAD_I], measured[LEAD_II]
df = pd.DataFrame(
    {
        TIME: time,
        **measured,
        # Einthoven / Goldberger relations hold at every sample
        LEAD_III: lead_ii - lead_i,
        LEAD_AVR: -(lead_i + lead_ii) / 2,
        LEAD_AVL: lead_i - lead_ii / 2,
        LEAD_AVF: lead_ii - lead_i / 2,
    }
)

# Plot: reads only df and the constants above
rhythm_s = df[TIME].max()
strip_s = rhythm_s / 4  # four panel columns per record
rhythm_lead = LEAD_II
leads_long = df[df[TIME] <= strip_s].melt(id_vars=TIME, value_vars=LEAD_COLUMNS, var_name=LEAD, value_name=VOLTAGE)
leads_long[LEAD] = pd.Categorical(leads_long[LEAD], categories=LEAD_COLUMNS, ordered=True)

# Paper geometry in pixels: one scale for all 13 strips and square cells (0.04 s as wide as 0.1 mV is tall)
canvas_w, canvas_h = CANVAS_PX
top_px, gap_px, bottom_px = MARGIN_PX
y_span = Y_RANGE_MV[1] - Y_RANGE_MV[0]
px_per_s = min(
    PAPER_SHARE * canvas_w / (4 * strip_s),  # the four columns fill the paper width
    (canvas_h - top_px - gap_px - bottom_px) / (4 * y_span * CELL_S / CELL_MV),  # four strips fill the height
)
strip_w_px = strip_s * px_per_s
strip_h_px = y_span * px_per_s * CELL_S / CELL_MV
paper_left_px = (canvas_w - 4 * strip_w_px) / 2

# Canvas 3200x1800; the objects API draws the 12 leads as one faceted plot and the rhythm strip on its own axes.
fig = plt.figure(figsize=(canvas_w / DPI, canvas_h / DPI), dpi=DPI)
fig.set_facecolor(PAGE_BG)
(
    so.Plot(leads_long, x=TIME, y=VOLTAGE)
    .facet(col=LEAD, order=LEAD_COLUMNS, wrap=4)
    .add(so.Line(color=BRAND, linewidth=0.9))
    .limit(x=(0, strip_s), y=Y_RANGE_MV)
    .label(x="", y="", title="")
    .share(x=True, y=True)
    .on(fig)
    .plot()
)
lead_axes = list(fig.axes)

# Rhythm strip: lead II across the whole paper width, on the same scale
rhythm_top_px = top_px + 3 * strip_h_px + gap_px
ax_rhythm = fig.add_axes(
    (
        paper_left_px / canvas_w,
        1 - (rhythm_top_px + strip_h_px) / canvas_h,
        4 * strip_w_px / canvas_w,
        strip_h_px / canvas_h,
    )
)
(
    so.Plot(df, x=TIME, y=rhythm_lead)
    .add(so.Line(color=BRAND, linewidth=0.8))
    .limit(x=(0, rhythm_s), y=Y_RANGE_MV)
    .label(x="", y="")
    .on(ax_rhythm)
    .plot()
)

# ECG paper on every strip: bold every 5 mm, light every 1 mm, steps widen on longer axes
for i, ax in enumerate([*lead_axes, ax_rhythm]):
    is_rhythm = ax is ax_rhythm
    row, col = divmod(i, 4)
    if not is_rhythm:
        ax.set_position(
            (
                (paper_left_px + col * strip_w_px) / canvas_w,
                1 - (top_px + (row + 1) * strip_h_px) / canvas_h,
                strip_w_px / canvas_w,
                strip_h_px / canvas_h,
            )
        )
    span = rhythm_s if is_rhythm else strip_s
    step = max(1, int(np.ceil(span / 12)))
    ax.set_xlim(0, span)
    ax.set_ylim(*Y_RANGE_MV)
    ax.set_title("")
    ax.xaxis.set_major_locator(ticker.MultipleLocator(BOLD_EVERY * CELL_S * step))
    ax.xaxis.set_minor_locator(ticker.MultipleLocator(CELL_S * step))
    ax.yaxis.set_major_locator(ticker.MultipleLocator(BOLD_EVERY * CELL_MV * step))
    ax.yaxis.set_minor_locator(ticker.MultipleLocator(CELL_MV * step))
    ax.grid(which="major", color=GRID_RED, alpha=grid_major_alpha, linewidth=0.5)
    ax.grid(which="minor", color=GRID_RED, alpha=grid_minor_alpha, linewidth=0.3)
    ax.set_facecolor(PAGE_BG)
    ax.set_xlabel("")
    ax.set_ylabel("")
    ax.tick_params(axis="both", which="both", length=0, labelbottom=False, labelleft=False)
    for spine in ax.spines.values():
        spine.set_color(GRID_RED)
        spine.set_alpha(grid_major_alpha)
        spine.set_linewidth(0.6)
    if not is_rhythm:
        ax.text(
            0.02, 0.96, LEAD_COLUMNS[i], transform=ax.transAxes, fontsize=10, fontweight="bold", color=INK, va="top"
        )

# 1 mV calibration pulse in the first panel, 5 mm wide, parked low-left clear of the trace.
cal_ax = lead_axes[0]
cal_x0 = 0.04 * strip_s
cal_base = Y_RANGE_MV[0] + 0.15
cal_ax.plot(
    [cal_x0, cal_x0, cal_x0 + CAL_S, cal_x0 + CAL_S],
    [cal_base, cal_base + CAL_MV, cal_base + CAL_MV, cal_base],
    color=INK,
    linewidth=1.2,
    zorder=8,
)
cal_ax.text(
    cal_x0 + CAL_S + 0.03 * strip_s, cal_base + CAL_MV / 2, "1 mV", fontsize=9, ha="left", va="center", color=INK_SOFT
)

# Rhythm strip label below its trace, scale note at the opposite corner
ax_rhythm.text(
    0.006,
    0.05,
    "II · rhythm strip",
    transform=ax_rhythm.transAxes,
    fontsize=10,
    fontweight="bold",
    color=INK,
    va="bottom",
)
ax_rhythm.text(
    0.995,
    0.05,
    "25 mm/s   ·   10 mm/mV",
    transform=ax_rhythm.transAxes,
    fontsize=10,
    ha="right",
    va="bottom",
    color=INK_SOFT,
)

# Title
fig.suptitle("ecg-twelve-lead · python · seaborn · anyplot.ai", fontsize=14, fontweight="medium", color=INK, y=0.965)

# Save - exact 3200x1800 (8x4.5 in @ 400 dpi); no bbox_inches so canvas stays on target
fig.savefig(f"plot-{THEME}.png", dpi=DPI, facecolor=PAGE_BG)
