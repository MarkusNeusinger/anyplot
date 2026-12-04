"""anyplot.ai
ecg-twelve-lead: ECG/EKG 12-Lead Waveform Display
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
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
FS = 1000  # sampling rate, Hz
HEART_RATE = 72  # beats per minute of the normal sinus rhythm
MM_PER_S = 25  # paper speed: 25 mm/s
MM_PER_MV = 10  # paper gain: 10 mm/mV
SMALL_S = 1 / MM_PER_S  # one small box in time: 1 mm = 0.04 s
SMALL_MV = 1 / MM_PER_MV  # one small box in voltage: 1 mm = 0.1 mV
BOLD_EVERY = 5  # a bold line every 5 mm
CAL_MV = 1.0  # calibration pulse height, mV
CAL_S = 5 * SMALL_S  # calibration pulse width, 5 mm = 0.2 s
BEAT_OFFSET = 0.55  # seconds of the beat already elapsed at t = 0, keeps the top-left corner of each strip quiet
# P-QRS-T model: Gaussian waves as (centre in the beat in s, width in s, amplitude in mV)
P_WAVE, Q_WAVE, R_WAVE, S_WAVE, T_WAVE = (
    (0.16, 0.025, 0.15),
    (0.24, 0.008, -0.12),
    (0.26, 0.012, 1.0),
    (0.28, 0.010, -0.2),
    (0.42, 0.040, 0.3),
)
# Panel geometry (px) and the clinical grid: 3 rows x 4 columns, leads listed column by column
PANEL_W, PANEL_H, GAP = 181, 75, 6
VIEW_PAD = (
    5.6  # extra px Vega-Lite leaves between concatenated views, counted so the strip ends flush with the last column
)
PANEL_SECONDS = 2.5  # one panel shows 2.5 s
N_ROWS = 3
STRIP_SECONDS = (
    PANEL_SECONDS * (4 * PANEL_W + 3 * (GAP + VIEW_PAD)) / PANEL_W
)  # the strip spans four panels at the panels' time scale

# Columns
TIME = "Time (s)"  # role: time
LEAD_I = "I"  # role: lead_I
LEAD_II = "II"  # role: lead_II
LEAD_III = "III"  # role: lead_III
LEAD_aVR = "aVR"  # role: lead_aVR
LEAD_aVL = "aVL"  # role: lead_aVL
LEAD_aVF = "aVF"  # role: lead_aVF
LEAD_V = ["V1", "V2", "V3", "V4", "V5", "V6"]  # role: lead_V
RHYTHM_LEAD = LEAD_II  # the lead drawn as the rhythm strip
LEADS = [LEAD_I, LEAD_II, LEAD_III, LEAD_aVR, LEAD_aVL, LEAD_aVF, *LEAD_V]  # clinical order, column by column
VOLTAGE = "Voltage (mV)"  # role: extra
LABEL = "Label"  # role: extra

# Data — synthetic normal sinus rhythm from a Gaussian P-QRS-T model
np.random.seed(42)
t = np.arange(0, STRIP_SECONDS, 1 / FS)
phase = (t + BEAT_OFFSET) % (60.0 / HEART_RATE)


def wave(centre, width, amp):
    return amp * np.exp(-((phase - centre) ** 2) / (2 * width**2))


single_beat = sum(wave(*w) for w in (P_WAVE, Q_WAVE, R_WAVE, S_WAVE, T_WAVE))
lead_factors = [0.8, 1.0, 0.5, -0.7, 0.3, 0.75, -0.4, 0.1, 0.6, 1.0, 0.9, 0.7]
# Precordial R-wave progression: the QRS peak and the S depth change from V1 to V6
precordial_r = [0.3, 0.5, 0.8, 1.2, 1.1, 0.9]
precordial_s = [1.5, 1.2, 0.8, 0.3, 0.2, 0.1]
signals = {}
for i, lead in enumerate(LEADS):
    signal = single_beat * lead_factors[i]
    if i >= len(LEADS) - len(precordial_r):
        k = i - (len(LEADS) - len(precordial_r))
        signal = signal + wave(R_WAVE[0], R_WAVE[1], precordial_r[k] - 1.0)
        signal = signal + wave(S_WAVE[0], S_WAVE[1], -(precordial_s[k] - 1.0) * 0.2)
    signals[lead] = signal + np.random.normal(0, 0.008, len(t))
df = pd.DataFrame({TIME: t, **signals})

# Plot — reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
TIME_F, VOLTAGE_F, LABEL_F = TIME.translate(ESCAPE), VOLTAGE.translate(ESCAPE), LABEL.translate(ESCAPE)

# Square ECG cells: the voltage span of a panel follows from the paper scale (25 mm/s, 10 mm/mV)
mm_px = PANEL_W / (PANEL_SECONDS * MM_PER_S)
y_span = PANEL_H / (MM_PER_MV * mm_px)
t0 = df[TIME].min()
strip_span = df[TIME].max() - t0
panel_df = df[df[TIME] <= t0 + PANEL_SECONDS]
y_top = np.ceil(panel_df[LEADS].max().max() / SMALL_MV) * SMALL_MV + 2 * SMALL_MV
y_bottom = y_top - y_span
n_cols = int(np.ceil(len(LEADS) / N_ROWS))
grid_layout = [[LEADS[c * N_ROWS + r] for c in range(n_cols)] for r in range(N_ROWS)]
strip_w = n_cols * PANEL_W + (n_cols - 1) * (GAP + VIEW_PAD)
y_scale = alt.Scale(domain=[y_bottom, y_top])

# ECG paper per time span: fine lines every 1 mm, bold lines every 5 mm
paper = {}
for span in (PANEL_SECONDS, strip_span):
    x_scale = alt.Scale(domain=[t0, t0 + span])
    v_fine = t0 + np.arange(
        0, span + 1e-9, max(SMALL_S, span / 500)
    )  # 1 mm, coarser only when the time unit is not seconds
    k_lo, k_hi = int(np.ceil(y_bottom / SMALL_MV)), int(np.floor(y_top / SMALL_MV))
    k_all = np.arange(k_lo, k_hi + 1, max(1, (k_hi - k_lo) // 200))  # coarser only when the voltage unit is not mV
    h_fine = k_all * SMALL_MV
    layers = []
    h_bold = h_fine[k_all % BOLD_EVERY == 0]
    v_bold = v_fine[np.arange(len(v_fine)) % BOLD_EVERY == 0]
    for lines, width, color, alpha in ((h_fine, 0.5, GRID_FINE, 0.6), (h_bold, 1.2, GRID_BOLD, 0.7)):
        layers.append(
            alt.Chart(pd.DataFrame({VOLTAGE: lines}))
            .mark_rule(color=color, strokeWidth=width, opacity=alpha)
            .encode(y=alt.Y(VOLTAGE_F, type="quantitative", scale=y_scale, axis=None))
        )
    for lines, width, color, alpha in ((v_fine, 0.5, GRID_FINE, 0.6), (v_bold, 1.2, GRID_BOLD, 0.7)):
        layers.append(
            alt.Chart(pd.DataFrame({TIME: lines}))
            .mark_rule(color=color, strokeWidth=width, opacity=alpha)
            .encode(x=alt.X(TIME_F, type="quantitative", scale=x_scale, axis=None))
        )
    paper[span] = alt.layer(*layers)


def text_layer(span, x, y, text, size, color, **mark):
    """One mark_text layer on the shared scales; x, y and text are lists of equal length."""
    frame = pd.DataFrame({TIME: x, VOLTAGE: y, LABEL: text})
    return (
        alt.Chart(frame)
        .mark_text(fontSize=size, fontWeight="bold", color=color, clip=True, **mark)
        .encode(
            x=alt.X(TIME_F, type="quantitative", scale=alt.Scale(domain=[t0, t0 + span]), axis=None),
            y=alt.Y(VOLTAGE_F, type="quantitative", scale=y_scale, axis=None),
            text=alt.Text(LABEL_F, type="nominal"),
        )
    )


def trace(span, data, width):
    """The ECG trace of one lead, drawn from a frame with the TIME and VOLTAGE columns."""
    return (
        alt.Chart(data)
        .mark_line(strokeWidth=width, interpolate="monotone", color=BRAND, clip=True)
        .encode(
            x=alt.X(TIME_F, type="quantitative", scale=alt.Scale(domain=[t0, t0 + span]), axis=None),
            y=alt.Y(VOLTAGE_F, type="quantitative", scale=y_scale, axis=None),
        )
    )


# Frame and fill of every view: theme tokens, set on each layered view because configure_view does not reach them
view_paper = alt.ViewBackground(stroke=PAPER_EDGE, strokeWidth=0.6, fill=ECG_PAPER, cornerRadius=2)

# 12 panels: label in the quiet top-left corner, one row of hconcat per grid row
rows = []
for row_leads in grid_layout:
    lead_charts = []
    for lead in row_leads:
        lead_df = panel_df[[TIME, lead]].rename(columns={lead: VOLTAGE})
        label = text_layer(PANEL_SECONDS, [t0], [y_top], [lead], 12, INK, align="left", baseline="top", dx=4, dy=3)
        panel = (paper[PANEL_SECONDS] + trace(PANEL_SECONDS, lead_df, 1.4) + label).properties(
            width=PANEL_W, height=PANEL_H, view=view_paper
        )
        lead_charts.append(panel)
    rows.append(alt.hconcat(*lead_charts, spacing=GAP))

# Rhythm strip: the full-length lead on the panels' scale (same mm/s and mm/mV)
rhythm_df = df[[TIME, RHYTHM_LEAD]].rename(columns={RHYTHM_LEAD: VOLTAGE})
px_per_s = PANEL_W / PANEL_SECONDS
baseline = rhythm_df[VOLTAGE].median()

# P, R and T callouts of the first full beat, found from the data: R is the peak of the first beat
first_beat = rhythm_df.iloc[: len(rhythm_df) // 10]
r_time = first_beat.loc[first_beat[VOLTAGE].idxmax(), TIME]
wave_times = [r_time + P_WAVE[0] - R_WAVE[0], r_time, r_time + T_WAVE[0] - R_WAVE[0]]
# the R label sits beside the spike, kept three boxes below the strip's top edge so it is not clipped
wave_volts = list(np.minimum(np.interp(wave_times, rhythm_df[TIME], rhythm_df[VOLTAGE]), y_top - 3 * SMALL_MV))
annot = text_layer(
    strip_span,
    wave_times,
    wave_volts,
    ["P", "R", "T"],
    11,
    ANNOT,
    align="left",
    baseline="bottom",
    dx=4,
    dy=-2,
    fontStyle="italic",
)

# Calibration pulse (1 mV, 5 mm wide) at the start of the strip, labeled below the baseline
cal_frame = pd.DataFrame(
    {
        TIME: [t0, t0, t0 + CAL_S, t0 + CAL_S, t0 + 1.5 * CAL_S],
        VOLTAGE: [baseline, baseline + CAL_MV, baseline + CAL_MV, baseline, baseline],
    }
)
cal_pulse = (
    alt.Chart(cal_frame)
    .mark_line(strokeWidth=1.6, color=INK, clip=True)
    .encode(
        x=alt.X(TIME_F, type="quantitative", scale=alt.Scale(domain=[t0, t0 + strip_span]), axis=None),
        y=alt.Y(VOLTAGE_F, type="quantitative", scale=y_scale, axis=None),
    )
)
cal_label = text_layer(
    strip_span, [t0], [baseline], [f"{CAL_MV:g} mV"], 10, INK_SOFT, align="left", baseline="top", dx=2, dy=4
)
strip_label = text_layer(
    strip_span, [t0], [y_top], [RHYTHM_LEAD], 12, INK, align="left", baseline="top", dx=CAL_S * px_per_s + 6, dy=3
)
rhythm_strip = (
    paper[strip_span] + trace(strip_span, rhythm_df, 1.6) + strip_label + cal_pulse + cal_label + annot
).properties(width=strip_w, height=PANEL_H, view=view_paper)

# Style — combine all rows and the rhythm strip
chart = (
    alt.vconcat(*rows, rhythm_strip, spacing=GAP)
    .properties(
        title=alt.Title(
            "ecg-twelve-lead · python · altair · anyplot.ai",
            fontSize=18,
            fontWeight="bold",
            color=INK,
            anchor="middle",
            subtitle=[f"Normal Sinus Rhythm · {HEART_RATE} BPM · 12-Lead ECG", f"{MM_PER_S} mm/s · {MM_PER_MV} mm/mV"],
            subtitleFontSize=12,
            subtitleColor=INK_SOFT,
            offset=8,
        )
    )
    .configure_view(strokeWidth=0.6, stroke=PAPER_EDGE, fill=ECG_PAPER, cornerRadius=2)
    .configure_concat(spacing=GAP)
    .configure(background=PAGE_BG, padding={"left": 12, "right": 12, "top": 8, "bottom": 8})
)

# Save — render then pad to the exact 3200x1800 landscape target (no crop)
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")

TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
