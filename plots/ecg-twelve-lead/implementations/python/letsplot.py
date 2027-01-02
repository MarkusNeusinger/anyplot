""" anyplot.ai
ecg-twelve-lead: ECG/EKG 12-Lead Waveform Display
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 86/100 | Updated: 2027-01-02
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    coord_fixed,
    element_blank,
    element_rect,
    element_text,
    geom_path,
    geom_rect,
    geom_segment,
    geom_text,
    gggrid,
    ggplot,
    ggsize,
    labs,
    layer_tooltips,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)
from lets_plot.export import ggsave


LetsPlot.setup_html()

# Theme-adaptive chrome (Imprint palette + theme tokens)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# ECG-paper grid — classic red ruling, kept as theme-adaptive chrome so the
# iconic medical look survives on both the warm-cream and warm-black surfaces.
PAPER_TINT = "#FBF0EB" if THEME == "light" else "#241C19"
GRID_MINOR = "#EBD2CB" if THEME == "light" else "#3A2A26"
GRID_MAJOR = "#D49B8E" if THEME == "light" else "#5E3E35"
GRID_COL = "#BC7563" if THEME == "light" else "#7C4E43"

# ECG trace = Imprint brand green (position 1) — identical in both themes, only
# chrome flips. Green tracings are a real patient-monitor convention.
TRACE = "#009E73"

# Constants: ECG paper standard (25 mm/s, 10 mm/mV) and the clinical layout
MINOR_S, MAJOR_S = 0.04, 0.2  # 1 mm and 5 mm of paper in seconds
MINOR_MV, MAJOR_MV = 0.1, 0.5  # 1 mm and 5 mm of paper in mV
ROW_SPACING = 3.0  # vertical distance between strip baselines, in mV
LABEL_RAISE = 1.75  # lead label height above its baseline, in mV
PULSE_MV, PULSE_S = 1.0, 0.2  # calibration pulse: 10 mm high, 5 mm wide
BPM = 72  # normal sinus rhythm
P_ONSET, PR, QRS, QT = 0.04, 0.16, 0.09, 0.37  # beat timing in seconds: PR and QT from onset to onset and end

# Columns: set these to your table's column names
TIME = "Time (s)"  # role: time
LEAD_I = "Lead I (mV)"  # role: lead_I
LEAD_II = "Lead II (mV)"  # role: lead_II
LEAD_III = "Lead III (mV)"  # role: lead_III
LEAD_AVR = "Lead aVR (mV)"  # role: lead_aVR
LEAD_AVL = "Lead aVL (mV)"  # role: lead_aVL
LEAD_AVF = "Lead aVF (mV)"  # role: lead_aVF
LEAD_V = [
    "Lead V1 (mV)",
    "Lead V2 (mV)",
    "Lead V3 (mV)",
    "Lead V4 (mV)",
    "Lead V5 (mV)",
    "Lead V6 (mV)",
]  # role: lead_V

# Standard 3x4 layout: one row of the display per list
LAYOUT = [
    [LEAD_I, LEAD_AVR, LEAD_V[0], LEAD_V[3]],
    [LEAD_II, LEAD_AVL, LEAD_V[1], LEAD_V[4]],
    [LEAD_III, LEAD_AVF, LEAD_V[2], LEAD_V[5]],
]

# Data: replace this block with your own table, for example df = pd.read_csv("ecg.csv")
# (one row per sample, a time column and one column per lead, 2.5 s per strip)
fs = 500
t_strip = np.arange(int(fs * 2.5)) / fs
phase = t_strip % (60.0 / BPM)  # time since the start of the current beat
qrs_on = P_ONSET + PR
t_end = qrs_on + QT

# P-QRS-T complex as Gaussian components [P, Q, R, S, T]: centre and width in seconds
wave_centres = [P_ONSET + 0.05, qrs_on + 0.12 * QRS, qrs_on + 0.42 * QRS, qrs_on + 0.8 * QRS, t_end - 0.08]
wave_widths = [0.02, 0.0035, 0.0085, 0.0055, 0.032]
components = np.array(
    [np.exp(-((phase - mu) ** 2) / (2 * sd**2)) for mu, sd in zip(wave_centres, wave_widths, strict=True)]
)

# Peak of each wave per lead in mV; only I, II and V1-V6 are free, the other limb leads follow from I and II
lead_weights = {
    LEAD_I: [0.15, -0.07, 0.95, -0.10, 0.22],
    LEAD_II: [0.20, -0.10, 1.31, -0.15, 0.30],
    LEAD_V[0]: [0.07, 0.00, 0.20, -0.85, -0.06],
    LEAD_V[1]: [0.09, -0.02, 0.40, -0.95, 0.12],
    LEAD_V[2]: [0.10, -0.06, 0.75, -0.35, 0.22],
    LEAD_V[3]: [0.12, -0.10, 1.35, -0.18, 0.32],
    LEAD_V[4]: [0.12, -0.08, 1.05, -0.08, 0.28],
    LEAD_V[5]: [0.10, -0.05, 0.75, -0.04, 0.22],
}
leads = {TIME: t_strip}
for lead, weights in lead_weights.items():
    leads[lead] = np.asarray(weights) @ components
leads[LEAD_III] = leads[LEAD_II] - leads[LEAD_I]
leads[LEAD_AVR] = -(leads[LEAD_I] + leads[LEAD_II]) / 2
leads[LEAD_AVL] = leads[LEAD_I] - leads[LEAD_II] / 2
leads[LEAD_AVF] = leads[LEAD_II] - leads[LEAD_I] / 2
df = pd.DataFrame(leads)

# Plot: reads only df and the constants above
X, Y, XEND, YEND, XMIN, XMAX, YMIN, YMAX = "x", "y", "xend", "yend", "xmin", "xmax", "ymin", "ymax"
LEAD, STRIP, LABEL, REGION, PULSE = "lead", "strip", "label", "region", "pulse"
T_TIP, V_TIP = "Recording time (s)", "Voltage (mV)"  # tooltip columns: rounded to 0.01

rate = 1 / df[TIME].diff().median()
strip_duration = len(df) / rate
n_cols = max(len(row) for row in LAYOUT)
n_rows = len(LAYOUT)
total_time = n_cols * strip_duration
margin = 0.32 * strip_duration
y_rhythm = 0.0  # baseline of the full-width rhythm strip
y_base = [(n_rows - r) * ROW_SPACING for r in range(n_rows)]  # baseline of each grid row
y_paper_min = y_rhythm - 1.2
y_max = y_base[0] + 2.4  # room above the first row for its lead labels
y_note = y_paper_min - 0.6  # the scale note stands below the paper
y_min = y_paper_min - 1.1


def lead_name(column):
    return column.split()[1]


# Traces: each grid cell is shifted to its slot; the rhythm strip repeats Lead II across the full width
traces, labels = [], []
for r, row in enumerate(LAYOUT):
    for c, column in enumerate(row):
        start = df[TIME] + c * strip_duration
        traces.append(
            pd.DataFrame(
                {
                    X: start,
                    Y: df[column] + y_base[r],
                    T_TIP: start.round(2),
                    V_TIP: df[column].round(2),
                    LEAD: lead_name(column),
                    STRIP: f"{r}-{c}",
                }
            )
        )
        labels.append({X: start.iloc[0] + 0.05, Y: y_base[r] + LABEL_RAISE, LABEL: lead_name(column)})
rhythm = np.tile(df[LEAD_II].to_numpy(), n_cols)
rhythm_time = np.arange(len(rhythm)) / rate
traces.append(
    pd.DataFrame(
        {
            X: rhythm_time,
            Y: rhythm + y_rhythm,
            T_TIP: rhythm_time.round(2),
            V_TIP: rhythm.round(2),
            LEAD: lead_name(LEAD_II),
            STRIP: "rhythm",
        }
    )
)
labels.append({X: 0.05, Y: y_rhythm + LABEL_RAISE, LABEL: lead_name(LEAD_II)})
traces_df = pd.concat(traces, ignore_index=True)
labels_df = pd.DataFrame(labels)

# 1 mV calibration pulse on the paper at the start of each row and of the rhythm strip:
# a lead-in, a rectangular step 10 mm high and 5 mm wide, a lead-out, snapped to the ruling
cal_x = np.round(-margin / 2 / MINOR_S) * MINOR_S
stub = 2 * MINOR_S
cal_path = [(-stub, 0), (0, 0), (0, PULSE_MV), (PULSE_S, PULSE_MV), (PULSE_S, 0), (PULSE_S + stub, 0)]
cal_df = pd.DataFrame(
    [{X: cal_x + dx, Y: base + dy, PULSE: i} for i, base in enumerate([*y_base, y_rhythm]) for dx, dy in cal_path]
)
scale_df = pd.DataFrame({X: [total_time], Y: [y_note], LABEL: ["25 mm/s | 10 mm/mV"]})

# Paper regions behind each strip
row_rects_df = pd.DataFrame(
    [
        {
            XMIN: -margin,
            XMAX: total_time,
            YMIN: base - 1.2,
            YMAX: y_max if base == y_base[0] else base + 1.8,
            REGION: name,
        }
        for base, name in zip(
            [*y_base, y_rhythm], [f"Row {r + 1}" for r in range(n_rows)] + ["Rhythm strip"], strict=True
        )
    ]
)


def ruling(step_s, step_mv):
    """Vertical and horizontal ruling segments of the paper grid at the given spacing."""
    xs = -margin + step_s * np.arange(int(round((total_time + margin) / step_s)) + 1)
    ys = step_mv * np.arange(np.ceil(y_paper_min / step_mv - 1e-9), np.floor(y_max / step_mv + 1e-9) + 1)
    vertical = pd.DataFrame({X: xs, XEND: xs, Y: y_paper_min, YEND: y_max})
    horizontal = pd.DataFrame({Y: ys, YEND: ys, X: -margin, XEND: total_time})
    return vertical, horizontal


minor_v, minor_h = ruling(MINOR_S, MINOR_MV)
major_v, major_h = ruling(MAJOR_S, MAJOR_MV)
col_boundaries = strip_duration * np.arange(n_cols + 1)
col_sep = pd.DataFrame({X: col_boundaries, XEND: col_boundaries, Y: y_paper_min, YEND: y_max})

segment = aes(x=X, y=Y, xend=XEND, yend=YEND)
plot = (
    ggplot()
    # Paper-region backgrounds (lets-plot geom_rect)
    + geom_rect(
        aes(xmin=XMIN, xmax=XMAX, ymin=YMIN, ymax=YMAX),
        data=row_rects_df,
        fill=PAPER_TINT,
        alpha=0.5,
        color="rgba(0,0,0,0)",
        tooltips="none",
        inherit_aes=False,
    )
    # Minor and major grid
    + geom_segment(segment, data=minor_v, tooltips="none", color=GRID_MINOR, size=0.1, inherit_aes=False)
    + geom_segment(segment, data=minor_h, tooltips="none", color=GRID_MINOR, size=0.1, inherit_aes=False)
    + geom_segment(segment, data=major_v, tooltips="none", color=GRID_MAJOR, size=0.3, inherit_aes=False)
    + geom_segment(segment, data=major_h, tooltips="none", color=GRID_MAJOR, size=0.3, inherit_aes=False)
    # Column separators
    + geom_segment(segment, data=col_sep, tooltips="none", color=GRID_COL, size=0.6, inherit_aes=False)
    # 1mV calibration pulses
    + geom_path(aes(x=X, y=Y, group=PULSE), data=cal_df, color=INK, size=0.7, tooltips="none", inherit_aes=False)
    # ECG traces with interactive tooltips (lets-plot layer_tooltips)
    + geom_path(
        aes(x=X, y=Y, group=STRIP),
        data=traces_df,
        color=TRACE,
        size=0.9,
        tooltips=layer_tooltips()
        .format("Recording time (s)", ".2f")
        .format("Voltage (mV)", ".2f")
        .line(f"Lead|@{LEAD}")
        .line(f"@|@{{{T_TIP}}}")
        .line(f"@|@{{{V_TIP}}}"),
    )
    # Lead labels
    + geom_text(
        aes(x=X, y=Y, label=LABEL),
        data=labels_df,
        color=INK,
        size=7,
        fontface="bold",
        hjust=0,
        tooltips="none",
        inherit_aes=False,
    )
    # Scale annotation
    + geom_text(
        aes(x=X, y=Y, label=LABEL), data=scale_df, color=INK_MUTED, size=8, hjust=1, tooltips="none", inherit_aes=False
    )
    + scale_x_continuous(limits=[-margin, total_time], expand=[0, 0])
    + scale_y_continuous(limits=[y_min, y_max], expand=[0, 0])
    + labs(
        title="ecg-twelve-lead · python · letsplot · anyplot.ai",
        subtitle="Normal sinus rhythm · 72 bpm · standard 12-lead with continuous Lead II rhythm strip",
    )
    # Theme - ECG paper style
    + theme(
        plot_title=element_text(size=17, face="bold", color=INK, margin=[0, 0, 4, 0]),
        plot_subtitle=element_text(size=11, color=INK_MUTED, margin=[0, 0, 10, 0]),
        axis_title=element_blank(),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        axis_line=element_blank(),
        panel_background=element_rect(fill=PAGE_BG, color="rgba(0,0,0,0)"),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_grid=element_blank(),
        plot_margin=[28, 22, 16, 22],
        legend_position="none",
    )
    + coord_fixed(ratio=MINOR_S / MINOR_MV)  # 1 mm square cells: 25 mm/s against 10 mm/mV
    + ggsize(800, 450)
)

# A fixed aspect leaves the canvas outside the plot box transparent: a one-panel grid paints it
plot = gggrid([plot]) + ggsize(800, 450) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

# Save (scale 4x -> 3200 x 1800 px)
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
