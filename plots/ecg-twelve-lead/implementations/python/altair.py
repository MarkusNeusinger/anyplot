"""anyplot.ai
ecg-twelve-lead: ECG/EKG 12-Lead Waveform Display
Library: altair 6.2.1 | Python 3.13.13
Quality: pending | Updated: 2026-06-17
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BRAND = "#009E73"  # Imprint palette position 1 — the ECG trace (single data series)

# Theme-adaptive ECG paper: pink printout on light, dark red-tinted paper on dark
ECG_PAPER = "#FFF0EC" if THEME == "light" else "#2B1A18"
GRID_FINE = "#E8B4B4" if THEME == "light" else "#4A2A28"
GRID_BOLD = "#C87872" if THEME == "light" else "#6E3C38"
PAPER_EDGE = "#D4908A" if THEME == "light" else "#5A3A36"
ANNOT = "#AE3030" if THEME == "light" else "#E68B82"  # Imprint matte red — wave annotations

# Constants
LEAD_LABELS = ["I", "II", "III", "aVR", "aVL", "aVF", "V1", "V2", "V3", "V4", "V5", "V6"]  # standard lead names
# Clinical 3x4 layout: positions into the lead columns, one inner list per printed row
GRID_LAYOUT = [[0, 3, 6, 9], [1, 4, 7, 10], [2, 5, 8, 11]]
RHYTHM_LEAD = 1  # position of lead II, the rhythm strip
SMALL_MV, BIG_MV = 0.1, 0.5  # ECG paper at 10 mm/mV: 1 mm and 5 mm squares
SMALL_S, BIG_S = 0.04, 0.2  # ECG paper at 25 mm/s: 1 mm and 5 mm squares
CAL_MV, CAL_S = 1.0, 0.04  # calibration pulse: 1 mV high, one small square wide

# Columns: set these to your table's column names
TIME = "Time (s)"  # role: time
LEAD_I = "lead_I"  # role: lead_I
LEAD_II = "lead_II"  # role: lead_II
LEAD_III = "lead_III"  # role: lead_III
LEAD_AVR = "lead_aVR"  # role: lead_aVR
LEAD_AVL = "lead_aVL"  # role: lead_aVL
LEAD_AVF = "lead_aVF"  # role: lead_aVF
LEADS_V = ["lead_V1", "lead_V2", "lead_V3", "lead_V4", "lead_V5", "lead_V6"]  # role: lead_V
VOLTAGE = "Voltage (mV)"  # role: extra
LABEL = "Label"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("ecg.csv")
np.random.seed(42)
fs = 1000
duration = 2.5
t = np.linspace(0, duration, int(fs * duration))
beat_interval = 60.0 / 72
beat_t = np.linspace(0, beat_interval, int(fs * beat_interval))

# P wave, QRS complex (Q dip, R peak, S dip), T wave — each as Gaussian pulse
p_wave = 0.15 * np.exp(-((beat_t - 0.16) ** 2) / (2 * 0.025**2))
q_wave = -0.12 * np.exp(-((beat_t - 0.24) ** 2) / (2 * 0.008**2))
r_wave = 1.0 * np.exp(-((beat_t - 0.26) ** 2) / (2 * 0.012**2))
s_wave = -0.2 * np.exp(-((beat_t - 0.28) ** 2) / (2 * 0.010**2))
t_wave = 0.3 * np.exp(-((beat_t - 0.42) ** 2) / (2 * 0.040**2))
single_beat = p_wave + q_wave + r_wave + s_wave + t_wave

# Tile beats across full duration
n_beats = int(np.ceil(duration / beat_interval)) + 1
full_template = np.tile(single_beat, n_beats)[: len(t)]

# Lead-specific amplitude/polarity factors (order of the lead columns) and precordial R-wave progression
lead_factors = [0.8, 1.0, 0.5, -0.7, 0.3, 0.75, -0.4, 0.1, 0.6, 1.0, 0.9, 0.7]
precordial_r = [0.3, 0.5, 0.8, 1.2, 1.1, 0.9]
precordial_s = [1.5, 1.2, 0.8, 0.3, 0.2, 0.1]

lead_columns = [LEAD_I, LEAD_II, LEAD_III, LEAD_AVR, LEAD_AVL, LEAD_AVF, *LEADS_V]
columns = {TIME: t}
for i, factor in enumerate(lead_factors):
    signal = full_template * factor
    if i >= 6:
        r_mod = (precordial_r[i - 6] - 1.0) * np.exp(-((beat_t - 0.26) ** 2) / (2 * 0.012**2))
        s_mod = -(precordial_s[i - 6] - 1.0) * 0.2 * np.exp(-((beat_t - 0.28) ** 2) / (2 * 0.010**2))
        signal = signal + np.tile(r_mod + s_mod, n_beats)[: len(t)]
    columns[lead_columns[i]] = signal + np.random.normal(0, 0.008, len(t))
df = pd.DataFrame(columns)

# Plot: reads only df and the constants above
LEADS = [LEAD_I, LEAD_II, LEAD_III, LEAD_AVR, LEAD_AVL, LEAD_AVF, *LEADS_V]
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
TIME_F = TIME.translate(ESCAPE)
VOLT_F = VOLTAGE.translate(ESCAPE)
LABEL_F = LABEL.translate(ESCAPE)

# Axis domains from the data; headroom above the tallest R wave leaves room for the lead label
x_lo, x_hi = df[TIME].min(), df[TIME].max()
x_domain = [x_lo, x_hi]
v_min, v_max = df[LEADS].min().min(), df[LEADS].max().max()
y_hi = v_max * 1.5
y_lo = min(-0.8 * y_hi, v_min * 1.2)
y_domain = [y_lo, y_hi]
x_span, y_span = x_hi - x_lo, y_hi - y_lo

# Heart rate from the R-R interval of the rhythm lead (runs of samples above 60 % of the peak)
rhythm = df[LEADS[RHYTHM_LEAD]].to_numpy()
above = rhythm > 0.6 * np.nanmax(rhythm)
starts = np.flatnonzero(above & ~np.r_[False, above[:-1]])
ends = np.flatnonzero(above & ~np.r_[above[1:], False])
r_idx = np.array([s + np.argmax(rhythm[s : e + 1]) for s, e in zip(starts, ends, strict=True)], dtype=int)
r_times = df[TIME].to_numpy()[r_idx]
rate_text = f"{round(60 / np.diff(r_times).mean())} BPM · " if len(r_times) > 1 else ""

# Panel sizes: kept small so vl-convert padding still fits 3200x1800
panel_w, panel_h, rhythm_h = 181, 75, 60
col_spacing = row_spacing = 6

# ECG paper grid lines: fine at 1 mm, bold at 5 mm, anchored at 0 mV and the first sample
# (the ruling widens by whole factors when other data would need hundreds of rules)
mv_k = max(1, np.ceil(y_span / SMALL_MV / 40))
s_k = max(1, np.ceil(x_span / SMALL_S / 100))
small_mv, big_mv, small_s, big_s = SMALL_MV * mv_k, BIG_MV * mv_k, SMALL_S * s_k, BIG_S * s_k
fine_h_lines = pd.DataFrame({VOLTAGE: np.arange(np.ceil(y_lo / small_mv), y_hi / small_mv) * small_mv})
bold_h_lines = pd.DataFrame({VOLTAGE: np.arange(np.ceil(y_lo / big_mv), y_hi / big_mv) * big_mv})
fine_v_lines = pd.DataFrame({TIME: np.arange(x_lo, x_hi + small_s / 2, small_s)})
bold_v_lines = pd.DataFrame({TIME: np.arange(x_lo, x_hi + small_s / 2, big_s)})

# Reusable grid layers — created once, used in all panels
grid_layers = (
    alt.Chart(fine_h_lines)
    .mark_rule(color=GRID_FINE, strokeWidth=0.5, opacity=0.6)
    .encode(y=alt.Y(VOLT_F, type="quantitative", scale=alt.Scale(domain=y_domain), axis=None))
    + alt.Chart(bold_h_lines)
    .mark_rule(color=GRID_BOLD, strokeWidth=1.2, opacity=0.7)
    .encode(y=alt.Y(VOLT_F, type="quantitative", scale=alt.Scale(domain=y_domain), axis=None))
    + alt.Chart(fine_v_lines)
    .mark_rule(color=GRID_FINE, strokeWidth=0.5, opacity=0.6)
    .encode(x=alt.X(TIME_F, type="quantitative", scale=alt.Scale(domain=x_domain), axis=None))
    + alt.Chart(bold_v_lines)
    .mark_rule(color=GRID_BOLD, strokeWidth=1.2, opacity=0.7)
    .encode(x=alt.X(TIME_F, type="quantitative", scale=alt.Scale(domain=x_domain), axis=None))
)

# Build 3x4 lead grid using layered hconcat/vconcat composition
rows = []
for row_idx, row_positions in enumerate(GRID_LAYOUT):
    show_x = row_idx == len(GRID_LAYOUT) - 1
    lead_charts = []
    for pos in row_positions:
        lead_df = df[[TIME, LEADS[pos]]].rename(columns={LEADS[pos]: VOLTAGE})

        x_enc = (
            alt.X(
                TIME_F,
                type="quantitative",
                title=TIME,
                scale=alt.Scale(domain=x_domain),
                axis=alt.Axis(titleFontSize=12, labelFontSize=10, tickCount=6),
            )
            if show_x
            else alt.X(TIME_F, type="quantitative", scale=alt.Scale(domain=x_domain), axis=None)
        )

        signal_layer = (
            alt.Chart(lead_df)
            .mark_line(strokeWidth=1.4, interpolate="monotone", color=BRAND)
            .encode(x=x_enc, y=alt.Y(VOLT_F, type="quantitative", scale=alt.Scale(domain=y_domain), axis=None))
        )

        label_df = pd.DataFrame(
            {TIME: [x_lo + 0.025 * x_span], VOLTAGE: [y_hi - 0.055 * y_span], LABEL: [LEAD_LABELS[pos]]}
        )
        label_layer = (
            alt.Chart(label_df)
            .mark_text(fontSize=12, fontWeight="bold", align="left", baseline="top", color=INK)
            .encode(
                x=alt.X(TIME_F, type="quantitative", scale=alt.Scale(domain=x_domain)),
                y=alt.Y(VOLT_F, type="quantitative", scale=alt.Scale(domain=y_domain)),
                text=alt.Text(LABEL_F, type="nominal"),
            )
        )

        panel = (grid_layers + signal_layer + label_layer).properties(width=panel_w, height=panel_h)
        lead_charts.append(panel)
    rows.append(alt.hconcat(*lead_charts, spacing=col_spacing))

# Rhythm strip — full-length rhythm lead across bottom
rhythm_df = df[[TIME, LEADS[RHYTHM_LEAD]]].rename(columns={LEADS[RHYTHM_LEAD]: VOLTAGE})
rhythm_signal = (
    alt.Chart(rhythm_df)
    .mark_line(strokeWidth=1.6, interpolate="monotone", color=BRAND)
    .encode(
        x=alt.X(
            TIME_F,
            type="quantitative",
            title=TIME,
            scale=alt.Scale(domain=x_domain),
            axis=alt.Axis(titleFontSize=12, labelFontSize=10, tickCount=10),
        ),
        y=alt.Y(VOLT_F, type="quantitative", scale=alt.Scale(domain=y_domain), axis=None),
    )
)

rhythm_label_df = pd.DataFrame(
    {TIME: [x_hi - 0.01 * x_span], VOLTAGE: [y_hi - 0.055 * y_span], LABEL: [f"{LEAD_LABELS[RHYTHM_LEAD]} (rhythm)"]}
)
rhythm_label = (
    alt.Chart(rhythm_label_df)
    .mark_text(fontSize=12, fontWeight="bold", align="right", baseline="top", color=INK)
    .encode(
        x=alt.X(TIME_F, type="quantitative", scale=alt.Scale(domain=x_domain)),
        y=alt.Y(VOLT_F, type="quantitative", scale=alt.Scale(domain=y_domain)),
        text=alt.Text(LABEL_F, type="nominal"),
    )
)

# Calibration pulse (rectangular step at the start of the rhythm strip)
cal_df = pd.DataFrame(
    {TIME: x_lo + CAL_S * np.array([0, 0, 1, 1, 2, 2]), VOLTAGE: CAL_MV * np.array([0.0, 1.0, 1.0, 0.0, 0.0, 0.0])}
)
cal_signal = (
    alt.Chart(cal_df)
    .mark_line(strokeWidth=1.6, color=INK)
    .encode(
        x=alt.X(TIME_F, type="quantitative", scale=alt.Scale(domain=x_domain)),
        y=alt.Y(VOLT_F, type="quantitative", scale=alt.Scale(domain=y_domain)),
    )
)
cal_label_df = pd.DataFrame({TIME: [x_lo + CAL_S], VOLTAGE: [CAL_MV * 1.12], LABEL: [f"{CAL_MV:g} mV"]})
cal_label = (
    alt.Chart(cal_label_df)
    .mark_text(fontSize=10, fontWeight="bold", align="center", baseline="bottom", color=INK_SOFT)
    .encode(
        x=alt.X(TIME_F, type="quantitative", scale=alt.Scale(domain=x_domain)),
        y=alt.Y(VOLT_F, type="quantitative", scale=alt.Scale(domain=y_domain)),
        text=alt.Text(LABEL_F, type="nominal"),
    )
)

# Waveform annotation on rhythm strip: P, R and T found around the first R peak of the rhythm lead
t_arr = df[TIME].to_numpy()
wave_idx, wave_names = [], []
if len(r_idx) > 0:
    r_first = r_times[0]
    p_win = (t_arr > r_first - 0.2) & (t_arr < r_first - 0.05) & ~np.isnan(rhythm)
    t_win = (t_arr > r_first + 0.08) & (t_arr < r_first + 0.3) & ~np.isnan(rhythm)
    if p_win.any() and t_win.any():
        wave_idx = [
            np.flatnonzero(p_win)[np.argmax(rhythm[p_win])],
            r_idx[0],
            np.flatnonzero(t_win)[np.argmax(rhythm[t_win])],
        ]
        wave_names = ["P", "R", "T"]
annot_data = pd.DataFrame({TIME: t_arr[wave_idx], VOLTAGE: rhythm[wave_idx], LABEL: wave_names})
annot_layer = (
    alt.Chart(annot_data)
    .mark_text(fontSize=11, fontWeight="bold", fontStyle="italic", align="center", dy=-12, color=ANNOT)
    .encode(
        x=alt.X(TIME_F, type="quantitative", scale=alt.Scale(domain=x_domain)),
        y=alt.Y(VOLT_F, type="quantitative", scale=alt.Scale(domain=y_domain)),
        text=alt.Text(LABEL_F, type="nominal"),
    )
)

rhythm_strip = (grid_layers + rhythm_signal + rhythm_label + cal_signal + cal_label + annot_layer).properties(
    width=panel_w * 4 + col_spacing * 3, height=rhythm_h
)

# Style — Combine all rows and rhythm strip
chart = (
    alt.vconcat(*rows, rhythm_strip, spacing=row_spacing)
    .properties(
        title=alt.Title(
            "ecg-twelve-lead · python · altair · anyplot.ai",
            fontSize=18,
            fontWeight="bold",
            color=INK,
            anchor="middle",
            subtitle=[f"Normal Sinus Rhythm · {rate_text}12-Lead ECG", "25 mm/s · 10 mm/mV"],
            subtitleFontSize=12,
            subtitleColor=INK_SOFT,
            offset=8,
        )
    )
    .configure_view(strokeWidth=0.6, stroke=PAPER_EDGE, fill=ECG_PAPER, cornerRadius=2)
    .configure_concat(spacing=row_spacing)
    .configure(background=PAGE_BG, padding={"left": 12, "right": 12, "top": 8, "bottom": 8})
)

# Save — render then pad to the exact 3200x1800 landscape target (no crop)
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")

TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
_w, _h = _img.size
if _w > TW or _h > TH:
    raise SystemExit(
        f"altair vl-convert produced {_w}×{_h}, exceeds target {TW}×{TH}. Shrink panel/title sizes and re-render."
    )
if _w < TW or _h < TH:
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _w) // 2, (TH - _h) // 2))
    _canvas.save(f"plot-{THEME}.png")
