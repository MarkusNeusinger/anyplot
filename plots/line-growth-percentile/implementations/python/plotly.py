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


# Theme-adaptive chrome — Imprint palette
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette position 1 — patient overlay (primary data series)
PATIENT_COLOR = "#009E73"

# Constants
MEDIAN_COL = "P50"  # the emphasized reference curve
Z_SCORES = [-1.881, -1.282, -0.674, 0.0, 0.674, 1.282, 1.881]  # normal z-score of each percentile

# Column constants
AGE = "Age (months)"  # role: age_months
MEASUREMENT = "Weight (kg)"  # role: measurement
PERCENTILES = ["P3", "P10", "P25", "P50", "P75", "P90", "P97"]  # role: percentile_
PATIENT_AGE = "Patient age (months)"  # role: patient_age
PATIENT_VALUE = "Patient weight (kg)"  # role: patient_value

# Data: replace this block with your own table, for example df = pd.read_csv("growth.csv")
# One row per month of age: reference percentile columns plus the patient's visits (NaN between visits)
age_months = np.arange(0, 37, 1)

# Synthetic reference curves approximating WHO weight-for-age boys (z-score multipliers)
median = 3.3 + 0.7 * age_months - 0.008 * age_months**2 + 0.00005 * age_months**3
sd = 0.5 + 0.03 * age_months

# Individual patient — healthy boy tracked at well-child visits
patient_ages = np.array([0, 1, 2, 4, 6, 9, 12, 15, 18, 24, 30, 36])
patient_weights = np.array([3.5, 4.1, 4.8, 6.1, 7.2, 8.8, 10.3, 11.7, 13.0, 15.6, 17.7, 19.4])
visit = np.isin(age_months, patient_ages)

df = pd.DataFrame({AGE: age_months})
for col, z in zip(PERCENTILES, Z_SCORES, strict=True):
    df[col] = median + z * sd
df[PATIENT_AGE] = np.where(visit, age_months, np.nan)
df[PATIENT_VALUE] = np.nan
df.loc[visit, PATIENT_VALUE] = patient_weights

# Plot
patient = df.dropna(subset=[PATIENT_VALUE])

# Graduated blue fills — semantic exception: spec requires blue tones for boys' chart
# Increased opacity vs previous for better band visibility
band_fills = [
    "rgba(30, 80, 140, 0.42)",  # P3–P10 (outer edge)
    "rgba(50, 110, 170, 0.35)",  # P10–P25
    "rgba(80, 145, 210, 0.30)",  # P25–P50
    "rgba(80, 145, 210, 0.30)",  # P50–P75
    "rgba(50, 110, 170, 0.35)",  # P75–P90
    "rgba(30, 80, 140, 0.42)",  # P90–P97 (outer edge)
]

# Per-trace line colors (7 entries: P3, P10, P25, P50, P75, P90, P97)
band_line_colors = [
    "rgba(30, 80, 140, 0.55)",  # P3
    "rgba(30, 80, 140, 0.55)",  # P10
    "rgba(50, 110, 170, 0.45)",  # P25
    "rgba(25, 70, 130, 0.88)",  # P50 — emphasized median
    "rgba(50, 110, 170, 0.45)",  # P75
    "rgba(30, 80, 140, 0.55)",  # P90
    "rgba(30, 80, 140, 0.55)",  # P97
]
band_widths = [1.0, 1.0, 1.0, 2.5, 1.0, 1.0, 1.0]  # P50 thicker

fig = go.Figure()

# Percentile bands — idiomatic tonexty fill stacking
fills = [None, *band_fills]  # the lowest curve has nothing below it to fill to
for i, pct_label in enumerate(PERCENTILES):
    pct_data = df[pct_label]
    fig.add_trace(
        go.Scatter(
            x=df[AGE],
            y=pct_data,
            mode="lines",
            line={"color": band_line_colors[i], "width": band_widths[i]},
            fill="tonexty" if fills[i] else None,
            fillcolor=fills[i],
            showlegend=False,
            name=pct_label,
            hovertemplate=("<b>%{fullData.name}</b><br>Age: %{x} months<br>Weight: %{y:.1f} kg<extra></extra>"),
        )
    )

# Right-margin percentile labels with anti-crowding spacing
label_data = [(df[col].iloc[-1], col) for col in PERCENTILES]
# Increased min_gap from 0.55 → 0.80 to fix crowding at lower percentiles
min_gap = 0.80
label_positions = [y for y, _ in label_data]
for i in range(1, len(label_positions)):
    if label_positions[i] - label_positions[i - 1] < min_gap:
        label_positions[i] = label_positions[i - 1] + min_gap

for (_, pct_label), y_pos in zip(label_data, label_positions, strict=False):
    is_median = pct_label == MEDIAN_COL
    fig.add_annotation(
        x=df[AGE].max() + 1.3,
        y=y_pos,
        text=f"<b>{pct_label}</b>" if is_median else pct_label,
        showarrow=False,
        font={
            "size": 11 if is_median else 10,
            "color": "rgba(25, 70, 130, 0.95)" if is_median else "rgba(50, 100, 160, 0.80)",
            "family": "Arial",
        },
        xanchor="left",
    )

# Patient data — Imprint position 1 (green) for strong contrast against blue reference bands
fig.add_trace(
    go.Scatter(
        x=patient[PATIENT_AGE],
        y=patient[PATIENT_VALUE],
        mode="lines+markers",
        line={"color": PATIENT_COLOR, "width": 3.0, "shape": "spline"},
        marker={"size": 10, "color": PATIENT_COLOR, "line": {"color": PAGE_BG, "width": 2}, "symbol": "circle"},
        name="Patient (Boy)",
        showlegend=True,
        customdata=np.column_stack([patient[PATIENT_AGE], patient[PATIENT_VALUE]]),
        hovertemplate=(
            "<b>Patient Visit</b><br>Age: %{customdata[0]:.0f} months<br>Weight: %{customdata[1]:.1f} kg<extra></extra>"
        ),
    )
)

# Clinical annotation — percentile position at 36 months
fig.add_annotation(
    x=patient[PATIENT_AGE].iloc[-1] - 3,
    y=patient[PATIENT_VALUE].iloc[-1] + 1.0,
    text="<b>~25th percentile</b><br>at 36 months",
    showarrow=True,
    arrowhead=2,
    arrowsize=1,
    arrowwidth=1.5,
    arrowcolor=PATIENT_COLOR,
    ax=-60,
    ay=-40,
    font={"size": 10, "color": PATIENT_COLOR, "family": "Arial"},
    align="center",
    bordercolor=PATIENT_COLOR,
    borderwidth=1,
    borderpad=5,
    bgcolor=ELEVATED_BG,
)

# Title — font scaled for long string (formula: round(16 * 67 / len(title)))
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
        "tickfont": {"size": 10, "color": INK_SOFT},
        "range": [-0.5, df[AGE].max() + 4],
        "dtick": 3,
        "showgrid": True,
        "gridwidth": 1,
        "gridcolor": GRID,
        "zeroline": False,
        "linecolor": INK_SOFT,
        "tickcolor": INK_SOFT,
    },
    yaxis={
        "title": {"text": MEASUREMENT, "font": {"size": 12, "color": INK}, "standoff": 10},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "range": [0, df[PERCENTILES].to_numpy().max() * 1.07],
        "showgrid": True,
        "gridwidth": 1,
        "gridcolor": GRID,
        "zeroline": False,
        "linecolor": INK_SOFT,
        "tickcolor": INK_SOFT,
    },
    legend={
        "font": {"size": 10, "color": INK_SOFT},
        "x": 0.02,
        "y": 0.98,
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
    },
    hovermode="closest",
    hoverlabel={"font": {"size": 10}, "bgcolor": ELEVATED_BG},
    margin={"l": 80, "r": 95, "t": 60, "b": 65},
)

# Save — 3200×1800 landscape (width=800, height=450, scale=4)
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn", config={"displayModeBar": True, "scrollZoom": True})
