""" anyplot.ai
spiral-timeseries: Spiral Time Series Chart
Library: plotly 7.1.0 | Python 3.14.10
Quality: 88/100 | Updated: 2026-12-05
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
GRID = "rgba(26,26,23,0.10)" if THEME == "light" else "rgba(240,239,232,0.10)"

# Continuous data: Imprint single-polarity ramp, marks stops (colored lines on the page)
imprint_seq = (
    [[0.0, "#009E73"], [0.687, "#024582"], [1.0, "#351E45"]]
    if THEME == "light"
    else [[0.0, "#6F7E20"], [0.21, "#009E73"], [1.0, "#CDD9FF"]]
)

# Columns: set these to your table's column names
DATE = "Date"  # role: date
TEMP = "Temperature (°C)"  # role: value
CYCLE = "Cycle period"  # role: cycle_period

# Data: replace this block with your own table, for example df = pd.read_csv("temperatures.csv")
# Daily average temperatures 2019–2023 (temperate northern hemisphere)
np.random.seed(42)
dates = pd.date_range("2019-01-01", "2023-12-31", freq="D")
day_of_year = dates.day_of_year.values.astype(float)
years_since_start = (dates.year - dates.year.min()).values.astype(float)
seasonal = -12.0 * np.cos(2 * np.pi * day_of_year / 365.25)  # cold Jan, warm Jul
trend = years_since_start * 0.04  # gradual multi-year warming signal
noise = np.random.normal(0, 1.8, len(dates))
df = pd.DataFrame({DATE: dates, TEMP: 10.0 + seasonal + trend + noise, CYCLE: "year"})

# Plot: reads only df and the constants above
dates = pd.DatetimeIndex(df[DATE])
temperature = df[TEMP].to_numpy(dtype=float)
doy = dates.day_of_year.to_numpy(dtype=float)
cycle_idx = (dates.year - dates.year.min()).to_numpy(dtype=float)
n_cycles = int(cycle_idx.max()) + 1
first_year = int(dates.year.min())

# Archimedean spiral geometry (clockwise from top = Jan 1)
SPACING = 2.0
R0 = 1.2
frac = (doy - 1.0) / 365.25
theta = np.pi / 2.0 - 2 * np.pi * frac
r = R0 + (cycle_idx + frac) * SPACING
x_sp = r * np.cos(theta)
y_sp = r * np.sin(theta)

r_outer = R0 + n_cycles * SPACING  # outer boundary (end of the last cycle)
r_label = r_outer + 0.55  # month-label ring

vmin, vmax = float(np.nanmin(temperature)), float(np.nanmax(temperature))

# Figure
fig = go.Figure()

# 1. Circular ring guides at each cycle boundary
arc_t = np.linspace(0, 2 * np.pi, 361)
for k in range(n_cycles + 1):
    arc_r = R0 + k * SPACING
    fig.add_trace(
        go.Scatter(
            x=arc_r * np.cos(arc_t),
            y=arc_r * np.sin(arc_t),
            mode="lines",
            line=dict(color=GRID, width=1),
            hoverinfo="skip",
            showlegend=False,
        )
    )

# 2. Radial month dividers and labels
month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
for m, mname in enumerate(month_names):
    mt = np.pi / 2.0 - 2 * np.pi * (m / 12.0)
    fig.add_trace(
        go.Scatter(
            x=[0, (r_outer + 0.1) * np.cos(mt)],
            y=[0, (r_outer + 0.1) * np.sin(mt)],
            mode="lines",
            line=dict(color=GRID, width=1),
            hoverinfo="skip",
            showlegend=False,
        )
    )
    fig.add_annotation(
        x=r_label * np.cos(mt),
        y=r_label * np.sin(mt),
        text=mname,
        showarrow=False,
        font=dict(size=12, color=INK, family="Arial, sans-serif"),
        xanchor="center",
        yanchor="middle",
    )

# 3. Temperature-colored ribbon: one dense marker trace, colored per day by the
# ramp. Consecutive markers overlap, so the spiral reads as one unbroken stroke,
# and the same trace carries the hover text and the color bar.
fig.add_trace(
    go.Scatter(
        x=x_sp,
        y=y_sp,
        mode="markers",
        marker=dict(
            size=7,
            color=temperature,
            colorscale=imprint_seq,
            cmin=vmin,
            cmax=vmax,
            line=dict(width=0),
            showscale=True,
            colorbar=dict(
                title=dict(text="Temp (°C)", font=dict(size=12, color=INK), side="top"),
                tickfont=dict(size=10, color=INK_SOFT),
                orientation="h",
                bgcolor=ELEVATED_BG,
                bordercolor=INK_SOFT,
                borderwidth=1,
                thickness=12,
                len=0.18,
                xpad=6,
                ypad=6,
                x=0.995,
                xanchor="right",
                y=0.01,
                yanchor="bottom",
            ),
        ),
        text=[f"{d.strftime('%b %d, %Y')}: {t:.1f}°C" for d, t in zip(dates, temperature, strict=True)],
        hovertemplate="%{text}<extra></extra>",
        showlegend=False,
    )
)

# 5. Year labels at Jan 1 position (top of each ring), annotated with each
# year's average temperature to surface the multi-year warming trend alongside
# the seasonal pattern.
yearly_avg = pd.Series(temperature).groupby(dates.year.to_numpy()).mean()
for k, (yr, avg) in enumerate(yearly_avg.items()):
    fig.add_annotation(
        x=0.0,
        y=R0 + k * SPACING + 0.3,
        text=f"<b>{yr}</b> · {avg:.1f}°C",
        showarrow=False,
        font=dict(size=10, color=INK_MUTED, family="Arial, sans-serif"),
        xanchor="center",
        yanchor="bottom",
        bgcolor=PAGE_BG,
        borderpad=2,
    )

# 6. Trend callout in the empty lower-left corner, clear of the spiral and the labels
warming = yearly_avg.iloc[-1] - yearly_avg.iloc[0]
fig.add_annotation(
    x=0.01,
    y=0.01,
    xref="paper",
    yref="paper",
    text=(
        f"{yearly_avg.index[0]} → {yearly_avg.index[-1]} avg:<br>"
        f"{yearly_avg.iloc[0]:.1f}°C → {yearly_avg.iloc[-1]:.1f}°C ({warming:+.1f}°C)"
    ),
    showarrow=False,
    align="left",
    font=dict(size=11, color=INK_SOFT, family="Arial, sans-serif"),
    xanchor="left",
    yanchor="bottom",
)

# Layout (square canvas for circular chart)
ax_lim = r_label + 0.5
fig.update_layout(
    autosize=False,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    width=600,
    height=600,
    title=dict(
        text="spiral-timeseries · python · plotly · anyplot.ai",
        font=dict(size=16, color=INK, family="Arial, sans-serif"),
        x=0.5,
        xanchor="center",
        y=0.99,
        yanchor="top",
    ),
    xaxis=dict(range=[-ax_lim, ax_lim], scaleanchor="y", scaleratio=1, visible=False),
    yaxis=dict(range=[-ax_lim, ax_lim], visible=False),
    margin=dict(l=10, r=10, t=40, b=10),
    showlegend=False,
)

# Save — 600x600 @ scale=4 -> 2400x2400 (canonical square target)
fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
