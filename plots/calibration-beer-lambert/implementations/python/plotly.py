""" anyplot.ai
calibration-beer-lambert: Beer-Lambert Calibration Curve
Library: plotly 7.1.0 | Python 3.14.10
Quality: 87/100 | Updated: 2026-11-30
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from scipy import stats


# Theme tokens (Imprint palette — see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette — positions used
BRAND = "#009E73"  # calibration standards — position 1, always first series
BLUE = "#4467A3"  # regression line — position 3
RED = "#AE3030"  # unknown sample — semantic anchor for focal/reference point

# Columns: set these to your table's column names
CONCENTRATION = "Concentration (mg/L)"  # role: concentration
ABSORBANCE = "Absorbance"  # role: absorbance

# Constants
CONFIDENCE = 0.95  # coverage of the prediction interval

# Data: replace this block with your own table, for example df = pd.read_csv("standards.csv").
# The first row is the unknown sample: its absorbance is measured, its concentration is left empty.
np.random.seed(42)
standards = np.array([0.0, 2.0, 4.0, 6.0, 8.0, 10.0, 12.0, 14.0])
measured = 0.045 * standards + np.random.normal(0, 0.008, len(standards))
measured[0] = 0.003
df = pd.DataFrame({CONCENTRATION: [np.nan, *standards], ABSORBANCE: [0.38, *measured]})

# Plot
# Linear regression on the standards (rows with a known concentration)
cal = df.dropna(subset=[CONCENTRATION])
unknown = df[df[CONCENTRATION].isna()]
x_cal = cal[CONCENTRATION].to_numpy()
y_cal = cal[ABSORBANCE].to_numpy()
slope, intercept = np.polyfit(x_cal, y_cal, 1)
ss_res = np.sum((y_cal - (slope * x_cal + intercept)) ** 2)
ss_tot = np.sum((y_cal - np.mean(y_cal)) ** 2)
r_squared = 1 - ss_res / ss_tot

# Regression line and prediction interval, drawn a little beyond the standards
n = len(x_cal)
x_pad = 0.04 * (x_cal.max() - x_cal.min())
x_lo, x_hi = x_cal.min() - x_pad, x_cal.max() + x_pad
conc_fit = np.linspace(x_lo, x_hi, 200)
abs_fit = slope * conc_fit + intercept
mse = ss_res / (n - 2)
se_pred = np.sqrt(mse * (1 + 1 / n + (conc_fit - x_cal.mean()) ** 2 / np.sum((x_cal - x_cal.mean()) ** 2)))
t_crit = stats.t.ppf(0.5 + CONFIDENCE / 2, n - 2)
pred_upper = abs_fit + t_crit * se_pred
pred_lower = abs_fit - t_crit * se_pred
y_pad = 0.05 * (np.nanmax(pred_upper) - np.nanmin(pred_lower))
y_lo, y_hi = np.nanmin(pred_lower) - y_pad, np.nanmax(pred_upper) + y_pad

# Unknown sample: concentration read back from its absorbance
unknown_absorbance = unknown[ABSORBANCE].iloc[0]
unknown_concentration = (unknown_absorbance - intercept) / slope

# Title: shrink the font for long titles
title = "calibration-beer-lambert · python · plotly · anyplot.ai"
title_fontsize = round(16 * min(1.0, 67 / len(title)))

fig = go.Figure()

# 95% prediction interval band
fig.add_trace(
    go.Scatter(
        x=np.concatenate([conc_fit, conc_fit[::-1]]),
        y=np.concatenate([pred_upper, pred_lower[::-1]]),
        fill="toself",
        fillcolor="rgba(68,103,163,0.28)",
        line={"color": "rgba(0,0,0,0)"},
        name=f"{CONFIDENCE:.0%} Prediction Interval",
        showlegend=True,
        hoverinfo="skip",
    )
)

# Regression line
fig.add_trace(
    go.Scatter(
        x=conc_fit,
        y=abs_fit,
        mode="lines",
        name=f"Fit: y = {slope:.4f}x + {intercept:.4f}",
        line={"color": BLUE, "width": 3},
        hovertemplate="Conc: %{x:.2f} mg/L<br>Predicted Abs: %{y:.4f}<extra></extra>",
    )
)

# Calibration standards
fig.add_trace(
    go.Scatter(
        x=x_cal,
        y=y_cal,
        mode="markers",
        name="Calibration Standards",
        marker={"size": 17, "color": BRAND, "line": {"color": PAGE_BG, "width": 2}, "symbol": "circle"},
        hovertemplate="<b>Standard %{pointNumber}</b><br>Concentration: %{x:.1f} mg/L<br>Absorbance: %{y:.4f}<extra></extra>",
    )
)

# Unknown sample point
fig.add_trace(
    go.Scatter(
        x=[unknown_concentration],
        y=[unknown_absorbance],
        mode="markers",
        name=f"Unknown ({unknown_concentration:.1f} mg/L)",
        marker={"size": 21, "color": RED, "line": {"color": PAGE_BG, "width": 2}, "symbol": "diamond"},
        hovertemplate="<b>Unknown Sample</b><br>Concentration: %{x:.2f} mg/L<br>Absorbance: %{y:.4f}<extra></extra>",
    )
)

# Dashed guide lines from unknown sample to both axes
fig.add_shape(
    type="line",
    x0=unknown_concentration,
    y0=y_lo,
    x1=unknown_concentration,
    y1=unknown_absorbance,
    line={"color": RED, "width": 1.5, "dash": "dash"},
)
fig.add_shape(
    type="line",
    x0=x_lo,
    y0=unknown_absorbance,
    x1=unknown_concentration,
    y1=unknown_absorbance,
    line={"color": RED, "width": 1.5, "dash": "dash"},
)

# Regression equation and R² annotation — placed in lower-right area clear of legend
fig.add_annotation(
    x=0.97,
    y=0.06,
    xref="paper",
    yref="paper",
    text=f"<b>y = {slope:.4f}x + {intercept:.4f}</b><br>R² = {r_squared:.5f}",
    showarrow=False,
    font={"size": 16, "color": INK, "family": "Arial, sans-serif"},
    bgcolor=ELEVATED_BG,
    bordercolor=INK_SOFT,
    borderwidth=1,
    borderpad=10,
    align="right",
    xanchor="right",
    yanchor="bottom",
)

# Layout
fig.update_layout(
    autosize=False,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    title={
        "text": title,
        "font": {"size": title_fontsize, "color": INK, "family": "Arial, sans-serif"},
        "x": 0.5,
        "xanchor": "center",
    },
    xaxis={
        "title": {"text": CONCENTRATION, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "range": [x_lo, x_hi],
        "showgrid": False,
        "zeroline": False,
        "linecolor": INK_SOFT,
        "linewidth": 1,
        "ticks": "outside",
        "tickcolor": INK_SOFT,
    },
    yaxis={
        "title": {"text": ABSORBANCE, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "range": [y_lo, y_hi],
        "gridcolor": GRID,
        "gridwidth": 1,
        "zeroline": False,
        "linecolor": INK_SOFT,
        "linewidth": 1,
        "ticks": "outside",
        "tickcolor": INK_SOFT,
    },
    legend={
        "font": {"size": 10, "color": INK_SOFT},
        "x": 0.02,
        "y": 0.98,
        "xanchor": "left",
        "yanchor": "top",
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
    },
    margin={"l": 80, "r": 40, "t": 60, "b": 60},
)

# Save — landscape 3200×1800 (width=800, height=450, scale=4)
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
