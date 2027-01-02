""" anyplot.ai
ecg-twelve-lead: ECG/EKG 12-Lead Waveform Display
Library: pygal 3.1.3 | Python 3.14.11
Quality: 88/100 | Updated: 2027-01-02
"""

import os

import cairosvg
import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme-adaptive chrome (Imprint palette) — single script renders both themes
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette positions used here:
#   limb leads      -> brand green  #009E73 (first categorical series, always)
#   precordial V1-6 -> blue         #4467A3
#   ECG paper grid  -> matte red    #AE3030 (semantic: ECG grid is universally red)
LIMB = "#009E73"
PRECORDIAL = "#4467A3"
# Grid intensity tuned per theme so the red ECG grid reads on cream and near-black.
GRID_MAJOR = "rgba(174,48,48,0.55)" if THEME == "light" else "rgba(174,48,48,0.60)"
GRID_MINOR = "rgba(174,48,48,0.20)" if THEME == "light" else "rgba(174,48,48,0.26)"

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

# Constants — the standard 12-lead clinical layout and paper scale (true for any ECG)
PANEL_SECONDS = 2.5  # one clinical column shows 2.5 s at 25 mm/s
SIGNAL_RANGE_MV = 1.0  # the calibration pulse is 1 mV
LEAD_NAMES = {
    LEAD_I: "I",
    LEAD_II: "II",
    LEAD_III: "III",
    LEAD_AVR: "aVR",
    LEAD_AVL: "aVL",
    LEAD_AVF: "aVF",
    **{col: f"V{i + 1}" for i, col in enumerate(LEAD_V)},
}
grid_layout = [
    [LEAD_I, LEAD_AVR, LEAD_V[0], LEAD_V[3]],
    [LEAD_II, LEAD_AVL, LEAD_V[1], LEAD_V[4]],
    [LEAD_III, LEAD_AVF, LEAD_V[2], LEAD_V[5]],
]
RHYTHM_LEAD = LEAD_II  # the full-width strip along the bottom repeats Lead II

# Data: replace this block with your own table, for example df = pd.read_csv("ecg.csv")
sampling_rate = 1000
total_seconds = 11.2  # the rhythm strip at 25 mm/s (1 s = 1 x unit); each 2.5 s column uses the first part
t = np.linspace(0, total_seconds, int(sampling_rate * total_seconds), endpoint=False)
cycle_duration = 0.8  # 75 bpm

# Wave centres (s after the cycle start) for PR 0.18 s (P onset 0.10 -> QRS onset 0.28),
# QRS 0.10 s (0.28 -> 0.38) and QT 0.36 s (QRS onset -> T end at 0.64)
P_AT, Q_AT, R_AT, S_AT, T_AT = 0.14, 0.298, 0.330, 0.362, 0.505
P_SD, Q_SD, R_SD, S_SD, T_SD = 0.02, 0.008, 0.012, 0.008, 0.045

# Lead parameters: (p_amp, q_amp, r_amp, s_amp, t_amp). Only I and II are free among the
# limb leads; the other four follow from them at every sample. V1 and V2 start with an r (no q).
lead_params = {
    LEAD_I: (0.15, -0.08, 0.9, -0.15, 0.25),
    LEAD_II: (0.20, -0.10, 1.2, -0.20, 0.35),
    LEAD_V[0]: (0.10, 0.0, 0.3, -0.80, 0.15),
    LEAD_V[1]: (0.12, 0.0, 0.4, -1.00, 0.30),
    LEAD_V[2]: (0.15, -0.15, 1.0, -0.60, 0.35),
    LEAD_V[3]: (0.18, -0.10, 1.4, -0.30, 0.40),
    LEAD_V[4]: (0.18, -0.08, 1.2, -0.20, 0.35),
    LEAD_V[5]: (0.15, -0.06, 0.9, -0.15, 0.30),
}

signals = {}
for name, (p_a, q_a, r_a, s_a, t_a) in lead_params.items():
    signal = np.zeros_like(t)
    for cycle_start in np.arange(0, total_seconds, cycle_duration):
        tc = t - cycle_start
        mask = (tc >= 0) & (tc < cycle_duration)
        signal[mask] += p_a * np.exp(-((tc[mask] - P_AT) ** 2) / (2 * P_SD**2))
        signal[mask] += q_a * np.exp(-((tc[mask] - Q_AT) ** 2) / (2 * Q_SD**2))
        signal[mask] += r_a * np.exp(-((tc[mask] - R_AT) ** 2) / (2 * R_SD**2))
        signal[mask] += s_a * np.exp(-((tc[mask] - S_AT) ** 2) / (2 * S_SD**2))
        signal[mask] += t_a * np.exp(-((tc[mask] - T_AT) ** 2) / (2 * T_SD**2))
    signals[name] = signal

# Einthoven / augmented limb relations
lead_i, lead_ii = signals[LEAD_I], signals[LEAD_II]
table = {
    TIME: t,
    LEAD_I: lead_i,
    LEAD_II: lead_ii,
    LEAD_III: lead_ii - lead_i,
    LEAD_AVR: -(lead_i + lead_ii) / 2,
    LEAD_AVL: lead_i - lead_ii / 2,
    LEAD_AVF: lead_ii - lead_i / 2,
    **{col: signals[col] for col in LEAD_V},
}
df = pd.DataFrame(table)

# Plot
panel = df[df[TIME] < PANEL_SECONDS]

# Layout parameters (data units)
col_width = PANEL_SECONDS
col_gap = 0.3
col_offset = col_width + col_gap
row_height = 4.0  # 8 bold boxes per row
num_rows = len(grid_layout)
num_cols = len(grid_layout[0])
amp_scale = 1.0  # 10 mm/mV: 1 mV = 1 y unit = two bold (0.5 unit) boxes

# Chart coordinate range
x_min = -0.6
y_min = -13.2
y_max = 2.3

# Canvas (hard rule: landscape 3200x1800) and margins (kept pure so the
# injected-label affine transform below matches pygal's plot box).
WIDTH, HEIGHT = 3200, 1800
M_TOP, M_BOTTOM, M_LEFT, M_RIGHT = 120, 40, 24, 24
# Square paper cells: a bold box is 0.2 x units wide and 0.5 y units tall, so one x unit
# must span 2.5x the pixels of one y unit. The x range follows from the y range.
x_max = x_min + (y_max - y_min) * (WIDTH - M_LEFT - M_RIGHT) / (HEIGHT - M_TOP - M_BOTTOM) / 2.5

# Series colors in add() order: 4 grid + 3 calibration + 12 waveforms + 1 rhythm
grid_colors = (GRID_MAJOR, GRID_MAJOR, GRID_MINOR, GRID_MINOR)
cal_colors = (INK,) * num_rows
waveform_colors = ()
for row_leads in grid_layout:
    for lead_name in row_leads:
        waveform_colors += (PRECORDIAL,) if lead_name in LEAD_V else (LIMB,)
rhythm_color = (LIMB,)
all_colors = grid_colors + cal_colors + waveform_colors + rhythm_color

ecg_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=all_colors,
    label_font_size=0,
    major_label_font_size=0,
    legend_font_size=0,
    value_font_size=0,
    opacity="1",
    opacity_hover="1",
    stroke_opacity="1",
    stroke_opacity_hover="1",
    stroke_width=2.5,
    font_family="monospace",
)

chart = pygal.XY(
    width=WIDTH,
    height=HEIGHT,
    style=ecg_style,
    show_dots=False,
    stroke=True,
    show_x_guides=False,
    show_y_guides=False,
    show_legend=False,
    show_x_labels=False,
    show_y_labels=False,
    allow_interruptions=True,
    js=[],
    print_values=False,
    margin_top=M_TOP,
    margin_bottom=M_BOTTOM,
    margin_left=M_LEFT,
    margin_right=M_RIGHT,
    range=(y_min, y_max),
    xrange=(x_min, x_max),
)

# ECG paper grid — major lines every 0.5 mV / 0.2 s, minor every 0.1 mV / 0.04 s
major_h = []
for y_val in np.arange(y_min, y_max + 0.01, 0.5):
    major_h.extend([(x_min, float(y_val)), (x_max, float(y_val)), None])
chart.add(None, major_h, show_dots=False, stroke_style={"width": 1.6})

major_v = []
for x_val in np.arange(x_min, x_max + 0.01, 0.2):
    major_v.extend([(float(x_val), y_min), (float(x_val), y_max), None])
chart.add(None, major_v, show_dots=False, stroke_style={"width": 1.6})

minor_h = []
for y_val in np.arange(y_min, y_max + 0.01, 0.1):
    minor_h.extend([(x_min, float(y_val)), (x_max, float(y_val)), None])
chart.add(None, minor_h, show_dots=False, stroke_style={"width": 0.6})

minor_v = []
for x_val in np.arange(x_min, x_max + 0.01, 0.04):
    minor_v.extend([(float(x_val), y_min), (float(x_val), y_max), None])
chart.add(None, minor_v, show_dots=False, stroke_style={"width": 0.6})

# 1 mV calibration pulse at the left margin of each row
for row in range(num_rows):
    y_base = -row * row_height
    cal = [
        (-0.42, y_base),
        (-0.42, y_base + SIGNAL_RANGE_MV * amp_scale),
        (-0.22, y_base + SIGNAL_RANGE_MV * amp_scale),
        (-0.22, y_base),
    ]
    chart.add(None, cal, show_dots=False, stroke_style={"width": 3.0, "linecap": "square", "linejoin": "miter"})

# ECG waveforms — limb leads green, precordial leads blue (downsampled for size)
ds = 3
t_ds = panel[TIME].to_numpy()[::ds]
for row_idx, row_leads in enumerate(grid_layout):
    for col_idx, lead_name in enumerate(row_leads):
        signal = panel[lead_name].to_numpy()[::ds] * amp_scale
        x_off = col_idx * col_offset
        y_off = -row_idx * row_height
        pts = list(zip((t_ds + x_off).tolist(), (signal + y_off).tolist(), strict=True))
        stroke_w = 3.6 if lead_name in LEAD_V else 3.0
        chart.add(None, pts, show_dots=False, stroke_style={"width": stroke_w, "linecap": "round", "linejoin": "round"})

# Lead II rhythm strip across the bottom (full width)
rhythm_ds = 4
rx = df[TIME].to_numpy()[::rhythm_ds]
ry = df[RHYTHM_LEAD].to_numpy()[::rhythm_ds] * amp_scale + (-num_rows * row_height - 1.0)
rhythm_pts = list(zip(rx.tolist(), ry.tolist(), strict=True))
chart.add(None, rhythm_pts, show_dots=False, stroke_style={"width": 3.2, "linecap": "round", "linejoin": "round"})

# Render SVG, then inject title + lead labels + scale annotation as text.
svg = chart.render(is_unicode=True)

# Affine transform: data coords -> source pixels within the pure margin box.
plot_x0, plot_w = M_LEFT, WIDTH - M_LEFT - M_RIGHT
plot_y0, plot_h = M_TOP, HEIGHT - M_TOP - M_BOTTOM


def to_px(x, y):
    px = plot_x0 + (x - x_min) / (x_max - x_min) * plot_w
    py = plot_y0 + (y_max - y) / (y_max - y_min) * plot_h
    return px, py


labels_svg = ""

# Title (centered, INK)
labels_svg += (
    f'<text x="{WIDTH / 2:.0f}" y="78" font-family="monospace" font-size="60" '
    f'font-weight="bold" text-anchor="middle" fill="{INK}">'
    "ecg-twelve-lead · python · pygal · anyplot.ai</text>\n"
)

# Lead labels above each waveform
for row_idx, row_leads in enumerate(grid_layout):
    for col_idx, lead_name in enumerate(row_leads):
        x_off = col_idx * col_offset
        y_off = -row_idx * row_height
        px, py = to_px(x_off + 0.05, y_off + 1.75)
        labels_svg += (
            f'<text x="{px:.0f}" y="{py:.0f}" font-family="monospace" font-size="46" '
            f'font-weight="bold" fill="{INK}">{LEAD_NAMES[lead_name]}</text>\n'
        )

# Rhythm strip label
rpx, rpy = to_px(x_min + 0.3, -num_rows * row_height - 1.0 + 2.5)
labels_svg += (
    f'<text x="{rpx:.0f}" y="{rpy:.0f}" font-family="monospace" font-size="46" '
    f'font-weight="bold" fill="{INK}">II · rhythm</text>\n'
)

# Single scale annotation, bottom-right (no longer duplicated with x_title)
labels_svg += (
    f'<text x="{WIDTH - M_RIGHT - 6}" y="{HEIGHT - 16}" font-family="monospace" '
    f'font-size="44" fill="{INK_MUTED}" text-anchor="end">'
    "25 mm/s · 10 mm/mV · 1 mV cal</text>\n"
)

# pygal's `.reactive` rule sets the width on each path and beats the series width,
# so pulses, traces and the rhythm strip get an own rule on the path.
first_trace = len(grid_colors)
trace_rules = "".join(
    f".serie-{i} .reactive{{stroke-width:5px !important;stroke-opacity:1 !important}}"
    for i in range(first_trace, len(all_colors))
)
svg = svg.replace("</svg>", f"<style>{trace_rules}</style>\n" + labels_svg + "</svg>")

# Save — theme-suffixed PNG (gallery) + HTML (interactive detail view)
with open(f"plot-{THEME}.html", "w") as f:
    f.write(svg)
cairosvg.svg2png(bytestring=svg.encode("utf-8"), write_to=f"plot-{THEME}.png", output_width=WIDTH, output_height=HEIGHT)
