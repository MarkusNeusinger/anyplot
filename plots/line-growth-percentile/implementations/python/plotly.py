"""anyplot.ai
line-growth-percentile: Pediatric Growth Chart with Percentile Curves
Library: plotly 6.8.0 | Python 3.13.14
Quality: pending | Updated: 2026-06-20
"""

import os
import sys


# Prevent this file (plotly.py) from shadowing the installed plotly package
_this_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if not p or os.path.abspath(p) != _this_dir]

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from scipy.interpolate import PchipInterpolator
from scipy.stats import norm


# Theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: position 1 is the patient overlay, position 3 (blue) is the boys' reference bands
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
PATIENT_COLOR = IMPRINT_PALETTE[0]
BAND_BLUE = IMPRINT_PALETTE[2]
# Percentile labels and curves: Imprint blue, lifted on the dark page so the text keeps its contrast
CURVE_BLUE = "#4467A3" if THEME == "light" else "#8FA8DB"

# Constants
LEVELS = [3, 10, 25, 50, 75, 90, 97]  # percentile of each column below, bottom to top
MEDIAN_LEVEL = 50  # the 50th percentile gets the emphasized line and label
BAND_ALPHAS = [0.80, 0.55, 0.30, 0.30, 0.55, 0.80]  # darker at the extremes, lighter at the median

# Columns: set these to your table's column names
AGE = "Age (months)"  # role: age_months
WEIGHT = "Weight (kg)"  # role: measurement
PERCENTILE_COLS = ["P3", "P10", "P25", "P50", "P75", "P90", "P97"]  # role: percentile_
PATIENT_AGE = "Patient age (months)"  # role: patient_age
PATIENT_WEIGHT = "Patient weight (kg)"  # role: patient_value

# Data: replace this block with your own table, for example df = pd.read_csv("growth.csv")
# WHO-style weight-for-age for boys, 0-36 months, with one patient's well-child visits
anchor_ages = [0, 1, 2, 3, 6, 9, 12, 18, 24, 30, 36]
anchor_median = [3.3, 4.5, 5.6, 6.4, 7.9, 8.9, 9.6, 10.9, 12.2, 13.3, 14.3]
ages = np.arange(0, 37)
median = PchipInterpolator(anchor_ages, anchor_median)(ages)
spread = 0.48 + 0.031 * ages
visit_ages = [0, 1, 2, 4, 6, 9, 12, 15, 18, 24, 30, 36]
visit_weights = [3.4, 4.3, 5.2, 6.5, 7.4, 8.5, 9.2, 10.0, 10.7, 11.8, 12.6, 13.3]
df = pd.DataFrame({AGE: ages})
for col, level in zip(PERCENTILE_COLS, LEVELS, strict=True):
    df[col] = median + norm.ppf(level / 100) * spread
df[PATIENT_AGE] = df[AGE].where(df[AGE].isin(visit_ages))
df[PATIENT_WEIGHT] = df[AGE].map(dict(zip(visit_ages, visit_weights, strict=True)))

# Plot: reads only df and the constants above
visits = df.dropna(subset=[PATIENT_WEIGHT])
last_age = df[AGE].max()
last_row = df[df[AGE] == last_age].iloc[0]
last_visit = visits.iloc[-1]
patient_percentile = np.interp(last_visit[PATIENT_WEIGHT], last_row[PERCENTILE_COLS].to_numpy(float), LEVELS)

fig = go.Figure()

# Percentile curves bottom to top; each band fills down to the curve before it
for i, (col, pct) in enumerate(zip(PERCENTILE_COLS, LEVELS, strict=True)):
    is_median = pct == MEDIAN_LEVEL
    fig.add_trace(
        go.Scatter(
            x=df[AGE],
            y=df[col],
            mode="lines",
            line={"color": CURVE_BLUE if is_median else BAND_BLUE, "width": 3.5 if is_median else 1.2},
            fill="tonexty" if i > 0 else None,
            fillcolor=f"rgba(68, 103, 163, {BAND_ALPHAS[i - 1]})" if i > 0 else None,
            showlegend=False,
            name=f"P{pct}",
            customdata=np.full(len(df), pct),
            hovertemplate="<b>P%{customdata}</b><br>Age: %{x} months<br>Weight: %{y:.1f} kg<extra></extra>",
        )
    )

# Percentile labels in the right margin, each beside the end of its own curve
for col, pct in zip(PERCENTILE_COLS, LEVELS, strict=True):
    fig.add_annotation(
        x=last_age + 0.4,
        y=last_row[col],
        text=f"<b>P{pct}</b>" if pct == MEDIAN_LEVEL else f"P{pct}",
        showarrow=False,
        xanchor="left",
        font={"size": 13 if pct == MEDIAN_LEVEL else 11, "color": CURVE_BLUE, "family": "Arial"},
    )

# Patient overlay
fig.add_trace(
    go.Scatter(
        x=visits[PATIENT_AGE],
        y=visits[PATIENT_WEIGHT],
        mode="lines+markers",
        line={"color": PATIENT_COLOR, "width": 3.0},
        marker={"size": 10, "color": PATIENT_COLOR, "line": {"color": PAGE_BG, "width": 2}, "symbol": "circle"},
        name="Patient (boy)",
        customdata=visits[[PATIENT_AGE, PATIENT_WEIGHT]].to_numpy(),
        hovertemplate="<b>Patient visit</b><br>Age: %{customdata[0]:.0f} months<br>Weight: %{customdata[1]:.1f} kg<extra></extra>",
    )
)

# Callout on the last visit; its percentile is read off the curves at that age
fig.add_annotation(
    x=last_visit[PATIENT_AGE],
    y=last_visit[PATIENT_WEIGHT],
    text=f"<b>≈ P{patient_percentile:.0f}</b><br>at {last_visit[PATIENT_AGE]:.0f} months",
    showarrow=True,
    arrowhead=2,
    arrowwidth=1.5,
    arrowcolor=PATIENT_COLOR,
    ax=-30,
    ay=85,
    font={"size": 12, "color": INK, "family": "Arial"},
    align="center",
    bordercolor=PATIENT_COLOR,
    borderwidth=1.5,
    borderpad=5,
    bgcolor=ELEVATED_BG,
)

# Title — font scaled for the long string
title_text = "Weight-for-Age Boys (0–36 months) · line-growth-percentile · python · plotly · anyplot.ai"
title_fontsize = max(10, round(16 * 67 / len(title_text)))

fig.update_layout(
    autosize=False,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK, "family": "Arial"},
    template="plotly_white",
    title={
        "text": title_text,
        "font": {"size": title_fontsize, "color": INK},
        "x": 0.5,
        "xanchor": "center",
        "y": 0.98,
        "yanchor": "top",
    },
    xaxis={
        "title": {"text": AGE, "font": {"size": 12, "color": INK}, "standoff": 10},
        "tickfont": {"size": 11, "color": INK_SOFT},
        "range": [df[AGE].min() - 0.5, last_age + 4],
        "nticks": 13,
        "showgrid": True,
        "gridwidth": 1,
        "gridcolor": GRID,
        "zeroline": False,
        "linecolor": INK_SOFT,
        "tickcolor": INK_SOFT,
    },
    yaxis={
        "title": {"text": WEIGHT, "font": {"size": 12, "color": INK}, "standoff": 10},
        "tickfont": {"size": 11, "color": INK_SOFT},
        "range": [df[PERCENTILE_COLS[0]].min() - 0.5, df[PERCENTILE_COLS[-1]].max() * 1.04],
        "showgrid": True,
        "gridwidth": 1,
        "gridcolor": GRID,
        "zeroline": False,
        "linecolor": INK_SOFT,
        "tickcolor": INK_SOFT,
    },
    legend={
        "font": {"size": 11, "color": INK_SOFT},
        "x": 0.02,
        "y": 0.98,
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
    },
    hovermode="closest",
    hoverlabel={"font": {"size": 11}, "bgcolor": ELEVATED_BG},
    margin={"l": 80, "r": 40, "t": 60, "b": 65},
)

# Save — 3200×1800 landscape
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn", config={"displayModeBar": True, "scrollZoom": True})
