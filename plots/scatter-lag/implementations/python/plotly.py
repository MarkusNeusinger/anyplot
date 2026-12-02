"""anyplot.ai
scatter-lag: Lag Plot for Time Series Autocorrelation Diagnosis
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import os
import sys


# Remove the script's own directory from sys.path to prevent shadowing the installed
# plotly package (Python inserts the script dir as sys.path[0] when running a .py file).
_script_dir = os.path.dirname(os.path.abspath(__file__))
if sys.path and sys.path[0] == _script_dir:
    sys.path.pop(0)

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme-adaptive chrome — Imprint palette tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
RULE = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for marks (colored points on the page) — continuous time index
SEQ_MARKS = (
    [[0.0, "#009E73"], [0.687, "#024582"], [1.0, "#351E45"]]
    if THEME == "light"
    else [[0.0, "#6F7E20"], [0.21, "#009E73"], [1.0, "#CDD9FF"]]
)

# Columns: set these to your table's column names
VALUE = "Temperature (°C)"  # role: value
LAG_COL = "Lag order"  # role: lag

# Data: replace this block with your own table, for example df = pd.read_csv("series.csv")
np.random.seed(42)
n_points = 501
phi = 0.85
noise = np.random.normal(0, 1, n_points)
temperature = np.zeros(n_points)
temperature[0] = 20.0
for i in range(1, n_points):
    temperature[i] = phi * temperature[i - 1] + (1 - phi) * 20.0 + noise[i]
df = pd.DataFrame({VALUE: temperature, LAG_COL: 1})

# Plot: reads only df and the constants above
LAG = int(np.clip(round(df[LAG_COL].iloc[0]), 1, len(df) // 2))
series = df[VALUE].to_numpy()
y_t = series[:-LAG]
y_t_lag = series[LAG:]
time_index = np.arange(len(y_t))

# Pairs with both values present feed the statistics; a missing value leaves its mark out
valid = ~(np.isnan(y_t) | np.isnan(y_t_lag))

# Correlation coefficient
correlation = np.corrcoef(y_t[valid], y_t_lag[valid])[0, 1]

# Regression line through the data
slope, intercept = np.polyfit(y_t[valid], y_t_lag[valid], 1)
x_fit = np.array([np.nanmin(y_t), np.nanmax(y_t)])
y_fit = slope * x_fit + intercept

# Diagonal reference line bounds
data_min = min(np.nanmin(y_t), np.nanmin(y_t_lag))
data_max = max(np.nanmax(y_t), np.nanmax(y_t_lag))
padding = (data_max - data_min) * 0.05
line_min = data_min - padding
line_max = data_max + padding

fig = go.Figure()

# Scatter points colored by time index using the Imprint sequential ramp
fig.add_trace(
    go.Scatter(
        x=y_t,
        y=y_t_lag,
        mode="markers",
        marker={
            "size": 9,
            "color": time_index,
            "colorscale": SEQ_MARKS,
            "colorbar": {
                "title": {"text": "Time Index", "font": {"size": 12, "color": INK}},
                "tickfont": {"size": 10, "color": INK_SOFT},
                "thickness": 16,
                "len": 0.65,
                "outlinewidth": 0,
                "y": 0.5,
                "bgcolor": PAGE_BG,
                "tickcolor": INK_SOFT,
            },
            "opacity": 0.6,
            "line": {"width": 0.3, "color": "rgba(255,255,255,0.4)"},
        },
        hovertemplate=(
            "<b>Time %{customdata}</b><br>Temp at t: %{x:.1f} °C<br>Temp at t+"
            + str(LAG)
            + ": %{y:.1f} °C<extra></extra>"
        ),
        customdata=time_index,
        showlegend=False,
    )
)

# Diagonal reference line (y = x)
fig.add_trace(
    go.Scatter(
        x=[line_min, line_max],
        y=[line_min, line_max],
        mode="lines",
        line={"color": INK_MUTED, "width": 1.5, "dash": "dot"},
        hoverinfo="skip",
        name="y = x",
    )
)

# Regression trend line — Imprint blue (position 3)
fig.add_trace(
    go.Scatter(
        x=x_fit,
        y=y_fit,
        mode="lines",
        line={"color": IMPRINT_PALETTE[2], "width": 2.5},
        hoverinfo="skip",
        name="Least-squares fit",
    )
)

fig.update_layout(
    autosize=False,
    title={
        "text": "scatter-lag · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
        "y": 0.975,
    },
    xaxis={
        "title": {"text": f"{VALUE} at time t", "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "showgrid": True,
        "gridcolor": RULE,
        "gridwidth": 1,
        "zeroline": False,
        "showline": False,
        "ticks": "",
        "linecolor": INK_SOFT,
    },
    yaxis={
        "title": {"text": f"{VALUE} at time t+{LAG}", "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "showgrid": True,
        "gridcolor": RULE,
        "gridwidth": 1,
        "zeroline": False,
        "showline": False,
        "ticks": "",
        "linecolor": INK_SOFT,
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    showlegend=True,
    legend={
        "x": 0.98,
        "y": 0.04,
        "xanchor": "right",
        "yanchor": "bottom",
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "font": {"size": 12, "color": INK_SOFT},
    },
    margin={"l": 110, "r": 150, "t": 70, "b": 55},
)

# Subtitle annotation
fig.add_annotation(
    text=f"lag = {LAG}  |  {len(y_t)} pairs of observations",
    xref="paper",
    yref="paper",
    x=0.5,
    y=1.0,
    yshift=14,
    showarrow=False,
    font={"size": 12, "color": INK_MUTED},
    xanchor="center",
    yanchor="bottom",
)

# Correlation coefficient annotation
fig.add_annotation(
    text=f"<b>r = {correlation:.3f}</b>",
    xref="paper",
    yref="paper",
    x=0.04,
    y=0.97,
    showarrow=False,
    font={"size": 12, "color": INK},
    bgcolor=ELEVATED_BG,
    bordercolor=INK_SOFT,
    borderwidth=1,
    borderpad=8,
)

# Save — landscape 3200×1800 (width=800 height=450 scale=4)
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
