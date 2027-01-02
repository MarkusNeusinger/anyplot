"""anyplot.ai
ecg-twelve-lead: ECG/EKG 12-Lead Waveform Display
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    coord_cartesian,
    element_blank,
    element_line,
    element_rect,
    element_text,
    facet_wrap,
    geom_line,
    geom_segment,
    geom_text,
    ggplot,
    labs,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)


# Theme-adaptive chrome (see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# ECG-paper red grid — the iconic clinical convention (light red/pink), kept
# theme-adaptive so the warm cream / warm black page surfaces stay compliant.
GRID_MAJOR = "#D98C7A" if THEME == "light" else "#6B3A35"
GRID_MINOR = "#EBC9BD" if THEME == "light" else "#3A2623"

# Trace in Imprint brand green (#009E73, palette position 1) — also the classic
# bedside-monitor ECG colour, so the brand-first rule and the domain align.
TRACE = "#009E73"

# Constants: ECG paper and calibration standards (25 mm/s, 10 mm/mV)
MAJOR_S = 0.2  # 5 mm of paper in seconds
MINOR_S = 0.04  # 1 mm of paper in seconds
MAJOR_MV = 0.5  # 5 mm of paper in millivolts
MINOR_MV = 0.1  # 1 mm of paper in millivolts
CAL_MV = 1.0  # calibration pulse height: 10 mm
CAL_S = 0.2  # calibration pulse width: 5 mm
CAL_LABEL_MV = -0.28  # calibration label position below the baseline
PANEL_RATIO = 0.64  # panel height / width that fills the sheet, snapped to whole 5 mm squares below

# Beat timing in seconds (normal sinus rhythm at 72 bpm)
HEART_RATE = 72
PR = 0.16  # P onset to QRS onset
QRS = 0.09  # QRS duration
QT = 0.37  # QRS onset to T end

# Columns: set these to your table's column names (one column per lead)
TIME = "Time (s)"  # role: time
LEAD_I = "I"  # role: lead_I
LEAD_II = "II"  # role: lead_II
LEAD_III = "III"  # role: lead_III
LEAD_AVR = "aVR"  # role: lead_aVR
LEAD_AVL = "aVL"  # role: lead_aVL
LEAD_AVF = "aVF"  # role: lead_aVF
LEAD_V = ["V1", "V2", "V3", "V4", "V5", "V6"]  # role: lead_V
VOLTAGE = "Voltage (mV)"  # role: extra
LEAD = "Lead"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("ecg.csv")
# (one Time column plus one voltage column per lead)
np.random.seed(42)


def _gauss(t_arr, center, width, amplitude):
    return amplitude * np.exp(-((t_arr - center) ** 2) / (2 * width**2))


def _ecg_beat(t_arr, r_time, r_amp, s_amp, p_amp, t_amp):
    sigma = QRS / 8.5  # a Gaussian spans about +-3 sigma, so the QRS complex lasts QRS seconds
    qrs_onset = r_time - 3 * sigma
    t_sigma = 0.045
    p = _gauss(t_arr, qrs_onset - PR + 0.05, 0.022, p_amp)  # P wave starts PR before the QRS onset
    r = _gauss(t_arr, r_time, sigma, r_amp)
    s = _gauss(t_arr, r_time + 0.028, sigma, -s_amp)
    st = _gauss(t_arr, r_time + 0.08, 0.02, 0.03)
    tw = _gauss(t_arr, qrs_onset + QT - 2.5 * t_sigma, t_sigma, t_amp)  # T wave ends QT after the QRS onset
    return p + r + s + st + tw


sampling_rate = 500
duration = 2.5
hr_interval = 60.0 / HEART_RATE
t = np.linspace(0, duration, int(sampling_rate * duration), endpoint=False)
beat_times = np.arange(0.48, duration, hr_interval)  # first R wave at 0.48 s

# Lead morphology in mV: (R, S, P, T); the other limb leads follow from I and II
lead_params = {
    LEAD_I: (0.85, 0.12, 0.12, 0.25),
    LEAD_II: (1.15, 0.20, 0.18, 0.35),
    LEAD_V[0]: (0.25, 0.85, 0.08, 0.05),
    LEAD_V[1]: (0.35, 1.05, 0.10, 0.25),
    LEAD_V[2]: (0.60, 0.65, 0.12, 0.30),
    LEAD_V[3]: (1.25, 0.35, 0.14, 0.35),
    LEAD_V[4]: (1.10, 0.20, 0.13, 0.30),
    LEAD_V[5]: (0.85, 0.10, 0.11, 0.22),
}

signals = {}
for lead_name, (r_a, s_a, p_a, t_a) in lead_params.items():
    signal = np.zeros_like(t)
    for bt in beat_times:
        signal += _ecg_beat(t, bt, r_a, s_a, p_a, t_a)
    signals[lead_name] = signal + np.random.normal(0, 0.008, len(t))

lead_i, lead_ii = signals[LEAD_I], signals[LEAD_II]
df = pd.DataFrame(
    {
        TIME: t,
        LEAD_I: lead_i,
        LEAD_II: lead_ii,
        LEAD_III: lead_ii - lead_i,
        LEAD_AVR: -(lead_i + lead_ii) / 2,
        LEAD_AVL: lead_i - lead_ii / 2,
        LEAD_AVF: lead_ii - lead_i / 2,
        **{name: signals[name] for name in LEAD_V},
    }
)

# Plot: reads only df and the constants above
# Standard clinical 3x4 order: rows (I, aVR, V1, V4), (II, aVL, V2, V5), (III, aVF, V3, V6)
grid_order = [
    LEAD_I, LEAD_AVR, LEAD_V[0], LEAD_V[3],
    LEAD_II, LEAD_AVL, LEAD_V[1], LEAD_V[4],
    LEAD_III, LEAD_AVF, LEAD_V[2], LEAD_V[5],
]  # fmt: skip
n_leads = len(grid_order)
long_df = df.melt(id_vars=TIME, value_vars=grid_order, var_name=LEAD, value_name=VOLTAGE)
long_df[LEAD] = pd.Categorical(long_df[LEAD], categories=grid_order, ordered=True)


def lead_cat(names):
    return pd.Categorical(names, categories=grid_order, ordered=True)


t_end = df[TIME].max() + (df[TIME].iloc[1] - df[TIME].iloc[0])  # end of the strip
# symmetric voltage limit on a 5 mm line: the sheet-filling height, or the signal's peak when that is larger
v_fill = round(PANEL_RATIO * (t_end / MINOR_S) * MINOR_MV / 2 / MAJOR_MV) * MAJOR_MV
v_top = max(v_fill, np.ceil(long_df[VOLTAGE].abs().max() / MAJOR_MV) * MAJOR_MV)

# Lead labels at the top-left of each strip, above every trace and clear of the calibration pulse
label_df = pd.DataFrame(
    {TIME: [MINOR_S] * n_leads, VOLTAGE: [v_top - 0.1] * n_leads, LEAD: lead_cat(grid_order), "label": grid_order}
)

# 1 mV calibration pulse drawn as a rectangular step in the first lead
cal_seg_df = pd.DataFrame(
    {
        "x": [0.0, 0.0, CAL_S],
        "xend": [0.0, CAL_S, CAL_S],
        "y": [0.0, CAL_MV, CAL_MV],
        "yend": [CAL_MV, CAL_MV, 0.0],
        LEAD: lead_cat([grid_order[0]] * 3),
    }
)
cal_label_df = pd.DataFrame(
    {TIME: [0.0], VOLTAGE: [CAL_LABEL_MV], LEAD: lead_cat([grid_order[0]]), "label": [f"{CAL_MV:g} mV"]}
)

# ECG paper: major lines every 0.2 s / 0.5 mV, minor every 0.04 s / 0.1 mV
# coarser ruling by decades when the signal or the time span is far larger than a normal ECG, to keep the grid readable
ruling = 10 ** max(0, np.ceil(np.log10(v_top / 2.5)))
x_ruling = 10 ** max(0, np.ceil(np.log10(t_end / 2.5)))
x_minor = np.arange(0, t_end + 1e-9, MINOR_S * x_ruling).tolist()
x_major = np.arange(0, t_end + 1e-9, MAJOR_S * x_ruling).tolist()
x_labels = [f"{v:g}" if round(v / x_ruling, 6) % 1 == 0 else "" for v in x_major]  # whole seconds only
y_major = np.arange(-v_top, v_top + 1e-9, MAJOR_MV * ruling).tolist()
y_minor = np.arange(-v_top, v_top + 1e-9, MINOR_MV * ruling).tolist()
# square cells: one minor step spans the same length on both axes
panel_ratio = (2 * v_top / (MINOR_MV * ruling)) / (t_end / (MINOR_S * x_ruling))

plot = (
    ggplot(long_df, aes(x=TIME, y=VOLTAGE))
    + geom_line(color=TRACE, size=0.9)
    + geom_segment(aes(x="x", xend="xend", y="y", yend="yend"), data=cal_seg_df, color=INK, size=1.0, inherit_aes=False)
    + geom_text(aes(label="label"), data=label_df, size=8, ha="left", va="top", fontweight="bold", color=INK)
    + geom_text(aes(label="label"), data=cal_label_df, size=8, ha="left", va="top", color=INK_SOFT)
    + facet_wrap(LEAD, ncol=4)
    + scale_x_continuous(breaks=x_major, labels=x_labels, minor_breaks=x_minor, expand=(0, 0))
    + scale_y_continuous(breaks=y_major, minor_breaks=y_minor, expand=(0, 0))
    + coord_cartesian(xlim=(0, t_end), ylim=(-v_top, v_top))
    + labs(title="ecg-twelve-lead · python · plotnine · anyplot.ai", x=TIME, y=VOLTAGE)
    + theme(
        figure_size=(8, 4.5),
        aspect_ratio=panel_ratio,
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        panel_grid_major_x=element_line(color=GRID_MAJOR, size=0.5),
        panel_grid_major_y=element_line(color=GRID_MAJOR, size=0.5),
        panel_grid_minor_x=element_line(color=GRID_MINOR, size=0.25),
        panel_grid_minor_y=element_line(color=GRID_MINOR, size=0.25),
        strip_background=element_blank(),
        strip_text=element_blank(),
        text=element_text(size=7, color=INK_SOFT),
        axis_title=element_text(size=10, color=INK),
        axis_text_x=element_text(size=8, color=INK_SOFT),
        axis_text_y=element_text(size=8, color=INK_MUTED),
        plot_title=element_text(size=13, weight="bold", color=INK, margin={"b": 10}),
        panel_spacing_x=0.04,
        panel_spacing_y=0.05,
        axis_ticks=element_blank(),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
