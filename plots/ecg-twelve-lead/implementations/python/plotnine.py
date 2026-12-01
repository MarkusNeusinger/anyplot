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
CAL_MV = 1.0  # calibration pulse height
CAL_S = 0.1  # calibration pulse width
CAL_LABEL_MV = -0.28  # calibration label position below the baseline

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


def _ecg_beat(t_arr, bc, hri, p_amp, p_width, t_amp, t_width):
    p = _gauss(t_arr, bc - 0.16 * hri, p_width, p_amp)
    q = _gauss(t_arr, bc - 0.04 * hri, 0.007, -0.12)
    r = _gauss(t_arr, bc, 0.007, 1.2)
    s = _gauss(t_arr, bc + 0.025 * hri, 0.007, -0.20)
    st = _gauss(t_arr, bc + 0.08 * hri, 0.02, 0.03)
    tw = _gauss(t_arr, bc + 0.22 * hri, t_width, t_amp)
    return p + q + r + s + st + tw


sampling_rate = 500
duration = 2.5
hr_interval = 60.0 / 72  # normal sinus rhythm at 72 bpm
t = np.linspace(0, duration, int(sampling_rate * duration), endpoint=False)
beat_centers = np.arange(hr_interval * 0.35, duration, hr_interval)

# Lead-specific morphology: (scale, p_amp, p_width, t_amp, t_width)
lead_params = {
    LEAD_I: (0.55, 0.12, 0.025, 0.25, 0.04),
    LEAD_II: (1.0, 0.18, 0.028, 0.35, 0.045),
    LEAD_III: (0.45, 0.08, 0.022, 0.18, 0.038),
    LEAD_AVR: (-0.65, -0.10, 0.024, -0.22, 0.042),
    LEAD_AVL: (0.25, 0.06, 0.020, 0.10, 0.035),
    LEAD_AVF: (0.70, 0.14, 0.026, 0.28, 0.042),
    LEAD_V[0]: (-0.75, 0.08, 0.020, -0.18, 0.038),
    LEAD_V[1]: (-0.40, 0.10, 0.022, 0.12, 0.040),
    LEAD_V[2]: (0.35, 0.12, 0.024, 0.22, 0.042),
    LEAD_V[3]: (0.95, 0.15, 0.026, 0.32, 0.044),
    LEAD_V[4]: (0.70, 0.13, 0.025, 0.28, 0.043),
    LEAD_V[5]: (0.50, 0.11, 0.024, 0.22, 0.040),
}

columns = {TIME: t}
for lead_name, (scale, p_a, p_w, t_a, t_w) in lead_params.items():
    signal = np.zeros_like(t)
    for bc in beat_centers:
        signal += scale * _ecg_beat(t, bc, hr_interval, p_a, p_w, t_a, t_w)
    columns[lead_name] = signal + np.random.normal(0, 0.008, len(t))
df = pd.DataFrame(columns)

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
v_top = np.ceil(long_df[VOLTAGE].abs().max() / MAJOR_MV) * MAJOR_MV + MINOR_MV  # symmetric voltage limit

# Lead labels at the top-left of each strip
label_df = pd.DataFrame(
    {TIME: [CAL_S * 4] * n_leads, VOLTAGE: [v_top - 0.22] * n_leads, LEAD: lead_cat(grid_order), "label": grid_order}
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
ruling = 10 ** max(0, np.ceil(np.log10(v_top / 1.6)))
x_ruling = 10 ** max(0, np.ceil(np.log10(t_end / 2.5)))
x_minor = np.arange(0, t_end + 1e-9, MINOR_S * x_ruling).tolist()
y_major = np.arange(-v_top + MINOR_MV, v_top, MAJOR_MV * ruling).tolist()
y_minor = np.arange(-v_top + MINOR_MV, v_top, MINOR_MV * ruling).tolist()
x_labels = np.arange(0, t_end + 1e-9, 2.5 * MAJOR_S * x_ruling).tolist()

plot = (
    ggplot(long_df, aes(x=TIME, y=VOLTAGE))
    + geom_line(color=TRACE, size=0.9)
    + geom_segment(aes(x="x", xend="xend", y="y", yend="yend"), data=cal_seg_df, color=INK, size=1.0, inherit_aes=False)
    + geom_text(aes(label="label"), data=label_df, size=6, ha="left", va="top", fontweight="bold", color=INK)
    + geom_text(aes(label="label"), data=cal_label_df, size=4.5, ha="left", va="top", color=INK_SOFT)
    + facet_wrap(LEAD, ncol=4)
    + scale_x_continuous(breaks=x_labels, minor_breaks=x_minor, expand=(0.01, 0.01))
    + scale_y_continuous(breaks=y_major, minor_breaks=y_minor, expand=(0, 0))
    + coord_cartesian(xlim=(0, t_end), ylim=(-v_top, v_top))
    + labs(title="ecg-twelve-lead · python · plotnine · anyplot.ai", x=TIME, y=VOLTAGE)
    + theme(
        figure_size=(8, 4.5),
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
