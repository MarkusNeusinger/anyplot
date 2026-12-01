""" anyplot.ai
audiogram-clinical: Clinical Audiogram
Library: plotly 7.1.0 | Python 3.14.10
Quality: 86/100 | Updated: 2026-12-01
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette — semantic clinical colors (audiogram convention)
# Red-right / blue-left is the universal audiometric standard; use closest Imprint members
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
RIGHT_EAR_COLOR = IMPRINT_PALETTE[4]  # matte red (Imprint pos 5) — right ear
LEFT_EAR_COLOR = IMPRINT_PALETTE[2]  # blue (Imprint pos 3) — left ear

# Constants
# Severity bands: (label, dB_low, dB_high, fill_rgba), fills from Imprint hues at low opacity
SEVERITY_BANDS = [
    ("Normal", -10, 25, "rgba(0,158,115,0.07)"),
    ("Mild", 25, 40, "rgba(221,204,119,0.12)"),
    ("Moderate", 40, 55, "rgba(189,130,51,0.12)"),
    ("Mod. Severe", 55, 70, "rgba(196,117,253,0.09)"),
    ("Severe", 70, 90, "rgba(174,48,48,0.12)"),
    ("Profound", 90, 120, "rgba(174,48,48,0.22)"),
]

# Columns: set these to your table's column names
FREQUENCY = "Frequency (Hz)"  # role: frequency
THRESHOLD_RIGHT = "Right ear threshold (dB HL)"  # role: threshold_right
THRESHOLD_LEFT = "Left ear threshold (dB HL)"  # role: threshold_left
HEARING_LEVEL = "Hearing Level (dB HL)"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("audiogram.csv")
# Occupational noise-induced high-frequency sensorineural notch
df = pd.DataFrame(
    {
        FREQUENCY: [125, 250, 500, 1000, 2000, 4000, 8000],
        THRESHOLD_RIGHT: [10, 10, 15, 20, 30, 70, 55],  # classic 4 kHz noise notch
        THRESHOLD_LEFT: [15, 15, 20, 25, 35, 75, 60],  # slightly worse
    }
)

# Plot
freq_labels = [f"{f / 1000:g}k" if f >= 1000 else f"{f:g}" for f in df[FREQUENCY]]
x_range = [np.log10(df[FREQUENCY].min() / 1.25), np.log10(df[FREQUENCY].max() * 1.114)]
y_range = [SEVERITY_BANDS[-1][2], SEVERITY_BANDS[0][1]]  # inverted: loss increases downward

fig = go.Figure()

# Severity band shading (below data layer)
for _, y0, y1, color in SEVERITY_BANDS:
    fig.add_shape(
        type="rect", xref="paper", yref="y", x0=0, x1=1, y0=y0, y1=y1, fillcolor=color, line={"width": 0}, layer="below"
    )

# Severity band labels — right margin (outside plot, within figure)
for label, y0, y1, _ in SEVERITY_BANDS:
    fig.add_annotation(
        x=1.01,
        xref="paper",
        y=(y0 + y1) / 2,
        yref="y",
        text=label,
        showarrow=False,
        xanchor="left",
        font={"size": 10, "color": INK_MUTED},
    )

# Right ear — red circles, solid connecting line
fig.add_trace(
    go.Scatter(
        x=df[FREQUENCY],
        y=df[THRESHOLD_RIGHT],
        name="Right Ear (O)",
        mode="lines+markers",
        line={"color": RIGHT_EAR_COLOR, "width": 2.5},
        marker={
            "symbol": "circle",
            "size": 12,
            "color": RIGHT_EAR_COLOR,
            "line": {"color": RIGHT_EAR_COLOR, "width": 2},
        },
    )
)

# Left ear — blue crosses, dashed connecting line (standard audiogram convention)
fig.add_trace(
    go.Scatter(
        x=df[FREQUENCY],
        y=df[THRESHOLD_LEFT],
        name="Left Ear (X)",
        mode="lines+markers",
        line={"color": LEFT_EAR_COLOR, "width": 2.5, "dash": "dash"},
        marker={"symbol": "x", "size": 12, "color": LEFT_EAR_COLOR, "line": {"color": LEFT_EAR_COLOR, "width": 2.5}},
    )
)

# Title — compute fontsize from length
title = "audiogram-clinical · python · plotly · anyplot.ai"
n = len(title)
title_fontsize = max(11, round(16 * (67 / n if n > 67 else 1.0)))

fig.update_layout(
    autosize=False,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    margin={"l": 80, "r": 150, "t": 80, "b": 80},
    title={"text": title, "font": {"size": title_fontsize, "color": INK}},
    xaxis={
        "type": "log",
        "title": {"text": FREQUENCY, "font": {"size": 12, "color": INK}},
        "tickvals": df[FREQUENCY],
        "ticktext": freq_labels,
        "tickfont": {"size": 10, "color": INK_SOFT},
        "gridcolor": GRID,
        "linecolor": INK_SOFT,
        "showgrid": True,
        "range": x_range,
    },
    yaxis={
        "title": {"text": HEARING_LEVEL, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "gridcolor": GRID,
        "linecolor": INK_SOFT,
        "zerolinecolor": GRID,
        "showgrid": True,
        "range": y_range,
        "dtick": 10,
    },
    legend={
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "font": {"color": INK_SOFT, "size": 10},
        "x": 0.02,
        "y": 0.02,
        "xanchor": "left",
        "yanchor": "bottom",
    },
    font={"color": INK},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
