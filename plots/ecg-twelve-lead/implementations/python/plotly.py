""" anyplot.ai
ecg-twelve-lead: ECG/EKG 12-Lead Waveform Display
Library: plotly 7.1.0 | Python 3.14.11
Quality: 89/100 | Updated: 2027-01-02
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots


# Theme-adaptive chrome (Imprint palette)
THEME = os.getenv("ANYPLOT_THEME", "light")
LIGHT = THEME == "light"

PAGE_BG = "#FAF8F1" if LIGHT else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if LIGHT else "#242420"
INK = "#1A1A17" if LIGHT else "#F0EFE8"
INK_SOFT = "#4A4A44" if LIGHT else "#B8B7B0"
INK_MUTED = "#6B6A63" if LIGHT else "#A8A79F"

# ECG paper styling — printed paper on light, bedside monitor on dark.
# Both keep the medical-standard red/salmon grid the spec requires.
if LIGHT:
    PAPER_FILL = "#FFF5F0"  # warm pinkish ECG recording paper
    GRID_MINOR = "rgba(214, 150, 138, 0.32)"  # 1 mm light lines
    GRID_MAJOR = "rgba(196, 108, 96, 0.52)"  # 5 mm bold lines
    ZERO_LINE = "rgba(190, 100, 90, 0.45)"
else:
    PAPER_FILL = "#1A1A17"  # dark cardiac-monitor surface
    GRID_MINOR = "rgba(204, 120, 110, 0.18)"
    GRID_MAJOR = "rgba(214, 122, 110, 0.34)"
    ZERO_LINE = "rgba(214, 122, 110, 0.32)"

# Imprint palette position 1 — the brand green doubles as the classic
# green cardiac-monitor trace, so the single data series stays on-brand.
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
TRACE = IMPRINT_PALETTE[0]

# Constants: ECG paper standard (25 mm/s, 10 mm/mV): 1 mm = 0.04 s = 0.1 mV, 5 mm = 0.2 s = 0.5 mV
X_MAJOR, X_MINOR = 0.2, 0.04  # seconds per 5 mm / 1 mm
Y_MAJOR, Y_MINOR = 0.5, 0.1  # mV per 5 mm / 1 mm
Y_RANGE = (-1.1, 1.5)  # mV shown in every panel
PANEL_S = 2.5  # seconds shown per 3x4 panel
X_LEAD_IN = 0.34  # seconds left of the first sample, holds the calibration pulse
CAL_MV = 1.0  # calibration pulse height
CAL_START = -0.30  # calibration pulse start, seconds
CAL_WIDTH = 0.2  # calibration pulse step width, seconds (5 mm)

# Canvas layout in pixels, so one millimetre is the same length on both axes in every strip
CANVAS_W, CANVAS_H = 800, 450
MARGIN = {"l": 56, "r": 24, "t": 64, "b": 42}
COL_GAP_PX = 12

# Columns: set these to your table's column names
TIME = "Time (s)"  # role: time
LEAD_I = "I"  # role: lead_I
LEAD_II = "II"  # role: lead_II
LEAD_III = "III"  # role: lead_III
LEAD_AVR = "aVR"  # role: lead_aVR
LEAD_AVL = "aVL"  # role: lead_aVL
LEAD_AVF = "aVF"  # role: lead_aVF
LEAD_V = ["V1", "V2", "V3", "V4", "V5", "V6"]  # role: lead_V

# Data: replace this block with your own table, for example df = pd.read_csv("ecg.csv")
# (one row per sample: the time column plus one voltage column in mV per lead)
sampling_rate = 1000
duration = 11.7  # the Lead II rhythm strip runs the full width at the same scale as the panels
t = np.linspace(0, duration, int(sampling_rate * duration))

# 75 bpm: one beat every 0.8 s, the first R wave at 0.345 s, the last beat ends before the strip does
beat_interval = 0.8
first_r = 0.345
r_times = first_r + beat_interval * np.arange(int((duration - first_r - 0.35) / beat_interval) + 1)
tr = t[:, None] - r_times[None, :]  # seconds from each R peak, one column per beat

# Unit Gaussian waves (centre, width in s) around the R peak: PR 0.18 s, QRS 0.10 s, QT 0.36 s
wave_shape = {"P": (-0.175, 0.020), "Q": (-0.025, 0.008), "R": (0.0, 0.012), "S": (0.035, 0.012), "T": (0.20, 0.045)}
unit_wave = {
    name: np.exp(-((tr - centre) ** 2) / (2 * width**2)).sum(axis=1) for name, (centre, width) in wave_shape.items()
}

# Wave heights in mV (S is negative): leads I and II, then the six precordial leads
wave_mv = {
    LEAD_I: {"P": 0.10, "Q": -0.05, "R": 0.77, "S": -0.10, "T": 0.22},
    LEAD_II: {"P": 0.16, "Q": -0.10, "R": 1.19, "S": -0.20, "T": 0.35},
    LEAD_V[0]: {"P": 0.10, "Q": 0.0, "R": 0.30, "S": -0.85, "T": 0.0},
    LEAD_V[1]: {"P": 0.12, "Q": 0.0, "R": 0.45, "S": -1.00, "T": 0.30},
    LEAD_V[2]: {"P": 0.12, "Q": 0.0, "R": 0.90, "S": -0.75, "T": 0.35},
    LEAD_V[3]: {"P": 0.12, "Q": 0.0, "R": 1.30, "S": -0.45, "T": 0.35},
    LEAD_V[4]: {"P": 0.12, "Q": 0.0, "R": 1.10, "S": -0.20, "T": 0.30},
    LEAD_V[5]: {"P": 0.10, "Q": 0.0, "R": 0.85, "S": -0.10, "T": 0.22},
}

leads = {TIME: t}
for name, heights in wave_mv.items():
    leads[name] = sum(height * unit_wave[wave] for wave, height in heights.items())

# Limb leads from I and II at every sample (Einthoven / Goldberger relations)
leads[LEAD_III] = leads[LEAD_II] - leads[LEAD_I]
leads[LEAD_AVR] = -(leads[LEAD_I] + leads[LEAD_II]) / 2
leads[LEAD_AVL] = leads[LEAD_I] - leads[LEAD_II] / 2
leads[LEAD_AVF] = leads[LEAD_II] - leads[LEAD_I] / 2

df = pd.DataFrame(leads)

# Plot: reads only df and the constants above
# Standard clinical 3x4 column order + Lead II rhythm strip
grid_layout = [
    [LEAD_I, LEAD_AVR, LEAD_V[0], LEAD_V[3]],
    [LEAD_II, LEAD_AVL, LEAD_V[1], LEAD_V[4]],
    [LEAD_III, LEAD_AVF, LEAD_V[2], LEAD_V[5]],
]
n_rows = len(grid_layout)
n_cols = len(grid_layout[0])
rhythm_row = n_rows + 1
panel = df[df[TIME] < PANEL_S]

# Pixel geometry: 1 mm = 0.04 s = 0.1 mV, so pixels per mm is the same on both axes
plot_w = CANVAS_W - MARGIN["l"] - MARGIN["r"]
plot_h = CANVAS_H - MARGIN["t"] - MARGIN["b"]
col_w = (plot_w - (n_cols - 1) * COL_GAP_PX) / n_cols
px_per_s = col_w / (PANEL_S + X_LEAD_IN)
px_per_mv = px_per_s * X_MINOR / Y_MINOR  # 0.04 s and 0.1 mV span the same pixels
panel_h = (Y_RANGE[1] - Y_RANGE[0]) * px_per_mv
row_gap = (plot_h - rhythm_row * panel_h) / (rhythm_row - 1)
strip_end = -X_LEAD_IN + plot_w / px_per_s

fig = make_subplots(
    rows=rhythm_row,
    cols=n_cols,
    specs=[[{}] * n_cols] * n_rows + [[{"colspan": n_cols}] + [None] * (n_cols - 1)],
    row_heights=[1] * rhythm_row,
    vertical_spacing=row_gap / plot_h,
    horizontal_spacing=COL_GAP_PX / plot_w,
    subplot_titles=[lead for row in grid_layout for lead in row] + [f"Lead {LEAD_II} — Rhythm Strip"],
)

# ECG signal traces with interactive hover detail
for row_idx, row_leads in enumerate(grid_layout):
    for col_idx, lead_name in enumerate(row_leads):
        fig.add_trace(
            go.Scatter(
                x=panel[TIME],
                y=panel[lead_name],
                mode="lines",
                line={"color": TRACE, "width": 1.6, "simplify": False},
                showlegend=False,
                name=lead_name,
                hovertemplate=f"<b>{lead_name}</b><br>Time: %{{x:.3f}} s<br>Voltage: %{{y:.2f}} mV<extra></extra>",
            ),
            row=row_idx + 1,
            col=col_idx + 1,
        )

# Full-length Lead II rhythm strip
fig.add_trace(
    go.Scatter(
        x=df[TIME],
        y=df[LEAD_II],
        mode="lines",
        line={"color": TRACE, "width": 1.9, "simplify": False},
        showlegend=False,
        name=f"Lead {LEAD_II}",
        hovertemplate=f"<b>Lead {LEAD_II}</b><br>Time: %{{x:.3f}} s<br>Voltage: %{{y:.2f}} mV<extra></extra>",
    ),
    row=rhythm_row,
    col=1,
)

# 1 mV / 0.2 s calibration pulse at the left margin of every panel
cal_t = np.array([0.0, 0.0, 1.0, 1.0]) * CAL_WIDTH + CAL_START
cal_v = np.array([0.0, 1.0, 1.0, 0.0]) * CAL_MV

for row_idx in range(1, rhythm_row + 1):
    cols = range(1, n_cols + 1) if row_idx <= n_rows else [1]
    for col_idx in cols:
        fig.add_trace(
            go.Scatter(
                x=cal_t,
                y=cal_v,
                mode="lines",
                line={"color": INK_SOFT, "width": 1.3},
                showlegend=False,
                hoverinfo="skip",
            ),
            row=row_idx,
            col=col_idx,
        )

# Style — medical ECG grid on every axis
for row_idx in range(1, rhythm_row + 1):
    cols = range(1, n_cols + 1) if row_idx <= n_rows else [1]
    for col_idx in cols:
        fig.update_xaxes(
            range=[-X_LEAD_IN, strip_end if row_idx == rhythm_row else PANEL_S],
            dtick=X_MAJOR,
            minor={"dtick": X_MINOR, "gridcolor": GRID_MINOR, "gridwidth": 1, "showgrid": True},
            gridcolor=GRID_MAJOR,
            gridwidth=1.2,
            showgrid=True,
            zeroline=False,
            showticklabels=(row_idx == rhythm_row),
            tickfont={"size": 10, "color": INK_SOFT},
            ticks="",
            row=row_idx,
            col=col_idx,
        )
        fig.update_yaxes(
            range=list(Y_RANGE),
            dtick=Y_MAJOR,
            minor={"dtick": Y_MINOR, "gridcolor": GRID_MINOR, "gridwidth": 1, "showgrid": True},
            gridcolor=GRID_MAJOR,
            gridwidth=1.2,
            showgrid=True,
            zeroline=True,
            zerolinecolor=ZERO_LINE,
            zerolinewidth=1,
            showticklabels=False,
            ticks="",
            row=row_idx,
            col=col_idx,
        )

# Voltage / time axis labels on the reference panels
for ref_row in (1, rhythm_row):
    fig.update_yaxes(
        showticklabels=True,
        tickfont={"size": 10, "color": INK_SOFT},
        title_text="mV",
        title_font={"size": 12, "color": INK},
        row=ref_row,
        col=1,
    )
fig.update_xaxes(
    title_text=TIME,
    title_font={"size": 12, "color": INK},
    tickfont={"size": 10, "color": INK_SOFT},
    tickmode="array",
    tickvals=np.arange(0, strip_end, X_MAJOR),
    ticktext=[f"{s:g}" if round(s / X_MAJOR) % 5 == 0 else "" for s in np.arange(0, strip_end, X_MAJOR)],
    row=rhythm_row,
    col=1,
)

fig.update_layout(
    autosize=False,
    width=800,
    height=450,
    title={
        "text": "ecg-twelve-lead · python · plotly · anyplot.ai",
        "font": {"size": 17, "color": INK},
        "x": 0.5,
        "xanchor": "center",
        "y": 0.985,
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAPER_FILL,
    font={"color": INK},
    showlegend=False,
    margin=MARGIN,
    hoverlabel={"bgcolor": ELEVATED_BG, "font_size": 13, "font_color": INK, "bordercolor": INK_SOFT},
    hovermode="closest",
)

# Lead-name subplot titles — bold and legible for clinical identification
fig.for_each_annotation(lambda a: a.update(text=f"<b>{a.text}</b>"))
fig.update_annotations(font={"size": 13, "color": INK})

# Clinical context strip below the title
fig.add_annotation(
    text="<b>HR 75 bpm</b>  ·  Normal Sinus Rhythm  ·  25 mm/s, 10 mm/mV",
    xref="paper",
    yref="paper",
    x=0.5,
    y=1 + 24 / plot_h,
    showarrow=False,
    font={"size": 11, "color": INK_MUTED},
    xanchor="center",
    yanchor="bottom",
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
