"""anyplot.ai
ecg-twelve-lead: ECG/EKG 12-Lead Waveform Display
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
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
    geom_line,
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
PULSE_MV = 1.0  # calibration pulse height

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
np.random.seed(42)
fs = 500
t_strip = np.arange(int(fs * 2.5)) / fs
beat_period = 60.0 / 72  # normal sinus rhythm, 72 bpm
t_beat = np.arange(int(fs * beat_period)) / fs

# P-QRS-T complex as Gaussian components, weighted per lead [P, Q, R, S, T] in mV
components = np.array(
    [
        np.exp(-((t_beat - 0.10) ** 2) / (2 * 0.018**2)),
        np.exp(-((t_beat - 0.175) ** 2) / (2 * 0.004**2)),
        np.exp(-((t_beat - 0.19) ** 2) / (2 * 0.008**2)),
        np.exp(-((t_beat - 0.205) ** 2) / (2 * 0.005**2)),
        np.exp(-((t_beat - 0.34) ** 2) / (2 * 0.028**2)),
    ]
)
lead_weights = {
    LEAD_I: [0.15, -0.07, 0.95, -0.10, 0.22],
    LEAD_II: [0.20, -0.10, 1.30, -0.15, 0.30],
    LEAD_III: [0.07, -0.05, 0.45, -0.08, 0.12],
    LEAD_AVR: [-0.12, 0.06, -0.55, 0.10, -0.18],
    LEAD_AVL: [0.09, -0.03, 0.28, -0.05, 0.10],
    LEAD_AVF: [0.14, -0.07, 0.85, -0.12, 0.20],
    LEAD_V[0]: [0.07, 0.00, 0.22, -0.85, -0.06],
    LEAD_V[1]: [0.09, -0.02, 0.45, -0.55, 0.12],
    LEAD_V[2]: [0.10, -0.06, 0.75, -0.35, 0.22],
    LEAD_V[3]: [0.12, -0.10, 1.35, -0.18, 0.32],
    LEAD_V[4]: [0.12, -0.08, 1.05, -0.08, 0.28],
    LEAD_V[5]: [0.10, -0.05, 0.75, -0.04, 0.22],
}
leads = {TIME: t_strip}
for lead, weights in lead_weights.items():
    one_beat = np.asarray(weights) @ components
    signal = np.tile(one_beat, len(t_strip) // len(t_beat) + 1)[: len(t_strip)]
    leads[lead] = signal + np.random.normal(0, 0.015, len(t_strip))
df = pd.DataFrame(leads)

# Plot: reads only df and the constants above
X, Y, XEND, YEND, XMIN, XMAX, YMIN, YMAX = "x", "y", "xend", "yend", "xmin", "xmax", "ymin", "ymax"
LEAD, VOLTAGE, LABEL, REGION = "lead", "voltage", "label", "region"

rate = 1 / df[TIME].diff().median()
strip_duration = len(df) / rate
n_cols = max(len(row) for row in LAYOUT)
n_rows = len(LAYOUT)
total_time = n_cols * strip_duration
margin = 0.32 * strip_duration
y_rhythm = 0.0  # baseline of the full-width rhythm strip
y_base = [(n_rows - r) * ROW_SPACING for r in range(n_rows)]  # baseline of each grid row
y_min = y_rhythm - 1.7
y_max = y_base[0] + 2.2


def lead_name(column):
    return column.split()[1]


# Traces: each grid cell is shifted to its slot; the rhythm strip repeats Lead II across the full width
traces, labels = [], []
for r, row in enumerate(LAYOUT):
    for c, column in enumerate(row):
        start = df[TIME] + c * strip_duration
        traces.append(pd.DataFrame({TIME: start, VOLTAGE: df[column] + y_base[r], LEAD: lead_name(column)}))
        labels.append({TIME: start.iloc[0] + 0.05, VOLTAGE: y_base[r] + LABEL_RAISE, LABEL: lead_name(column)})
rhythm = np.tile(df[LEAD_II].to_numpy(), n_cols)
traces.append(
    pd.DataFrame(
        {TIME: np.arange(len(rhythm)) / rate, VOLTAGE: rhythm + y_rhythm, LEAD: lead_name(LEAD_II) + " rhythm"}
    )
)
labels.append({TIME: 0.05, VOLTAGE: y_rhythm + LABEL_RAISE, LABEL: lead_name(LEAD_II)})
traces_df = pd.concat(traces, ignore_index=True)
labels_df = pd.DataFrame(labels)

# 1 mV calibration pulses in the left margin of each row and of the rhythm strip
cal_x, cal_w = -margin / 2, margin / 6
cal_df = pd.DataFrame(
    [
        seg
        for base in [*y_base, y_rhythm]
        for seg in (
            {X: cal_x, Y: base, XEND: cal_x, YEND: base + PULSE_MV},
            {X: cal_x - cal_w, Y: base, XEND: cal_x + cal_w, YEND: base},
            {X: cal_x - cal_w, Y: base + PULSE_MV, XEND: cal_x + cal_w, YEND: base + PULSE_MV},
        )
    ]
)
scale_df = pd.DataFrame({X: [total_time - 0.05], Y: [y_rhythm - 1.4], LABEL: ["25 mm/s   |   10 mm/mV"]})

# Paper regions behind each strip
row_rects_df = pd.DataFrame(
    [
        {XMIN: 0, XMAX: total_time, YMIN: base - 1.2, YMAX: base + 1.8, REGION: name}
        for base, name in zip(
            [*y_base, y_rhythm], [f"Row {r + 1}" for r in range(n_rows)] + ["Rhythm strip"], strict=True
        )
    ]
)


def ruling(step_s, step_mv):
    """Vertical and horizontal ruling segments of the paper grid at the given spacing."""
    xs = np.arange(0, total_time + 0.01, step_s)
    ys = np.arange(np.floor(y_min), y_max + 0.01, step_mv)
    vertical = pd.DataFrame({X: xs, XEND: xs, Y: y_min, YEND: y_max})
    horizontal = pd.DataFrame({Y: ys, YEND: ys, X: 0.0, XEND: total_time})
    return vertical, horizontal


minor_v, minor_h = ruling(MINOR_S, MINOR_MV)
major_v, major_h = ruling(MAJOR_S, MAJOR_MV)
col_boundaries = strip_duration * np.arange(n_cols + 1)
col_sep = pd.DataFrame({X: col_boundaries, XEND: col_boundaries, Y: y_min, YEND: y_max})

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
        tooltips=layer_tooltips().line(f"@{REGION}"),
        inherit_aes=False,
    )
    # Minor and major grid
    + geom_segment(segment, data=minor_v, color=GRID_MINOR, size=0.1, inherit_aes=False)
    + geom_segment(segment, data=minor_h, color=GRID_MINOR, size=0.1, inherit_aes=False)
    + geom_segment(segment, data=major_v, color=GRID_MAJOR, size=0.3, inherit_aes=False)
    + geom_segment(segment, data=major_h, color=GRID_MAJOR, size=0.3, inherit_aes=False)
    # Column separators
    + geom_segment(segment, data=col_sep, color=GRID_COL, size=0.6, inherit_aes=False)
    # 1mV calibration pulses
    + geom_segment(segment, data=cal_df, color=INK, size=0.7, inherit_aes=False)
    # ECG traces with interactive tooltips (lets-plot layer_tooltips)
    + geom_line(
        aes(x=TIME, y=VOLTAGE, group=LEAD),
        data=traces_df,
        color=TRACE,
        size=0.9,
        tooltips=layer_tooltips().line(f"Lead: @{LEAD}").line(f"Time: @{{{TIME}}} s"),
    )
    # Lead labels
    + geom_text(
        aes(x=TIME, y=VOLTAGE, label=LABEL),
        data=labels_df,
        color=INK,
        size=7,
        fontface="bold",
        hjust=0,
        inherit_aes=False,
    )
    # Scale annotation
    + geom_text(aes(x=X, y=Y, label=LABEL), data=scale_df, color=INK_MUTED, size=8, hjust=1, inherit_aes=False)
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
