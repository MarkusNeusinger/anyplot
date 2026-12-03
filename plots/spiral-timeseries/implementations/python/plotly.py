"""anyplot.ai
spiral-timeseries: Spiral Time Series Chart
Library: plotly 6.9.0 | Python 3.13.15
Quality: pending | Updated: 2026-08-18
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

# Imprint continuous ramp for marks (single polarity), stops per theme
SEQ_MARKS = (
    [[0.0, "#009E73"], [0.687, "#024582"], [1.0, "#351E45"]]
    if THEME == "light"
    else [[0.0, "#6F7E20"], [0.21, "#009E73"], [1.0, "#CDD9FF"]]
)

# Constants
CYCLE_DAYS = 365.25  # one revolution = one year
SPACING = 2.0  # radial distance between neighbouring revolutions (Archimedean)
R0 = 1.2  # radius where the first cycle starts
SMOOTH_DAYS = 15  # rolling window for the color channel
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# Columns: set these to your table's column names
DATE = "Date"  # role: date
TEMPERATURE = "Temperature (°C)"  # role: value
CYCLE = "Cycle period"  # role: cycle_period

# Data: replace this block with your own table, for example df = pd.read_csv("temperature.csv", parse_dates=["Date"])
np.random.seed(42)
dates = pd.date_range("2019-01-01", "2023-12-31", freq="D")
day_of_year = dates.day_of_year.values.astype(float)
years_in = (dates.year - dates.year.min()).values.astype(float)
seasonal = -12.0 * np.cos(2 * np.pi * day_of_year / CYCLE_DAYS)  # cold Jan, warm Jul
trend = years_in * 0.15  # gentle multi-year warming signal
noise = np.random.normal(0, 1.8, len(dates))
df = pd.DataFrame({DATE: dates, TEMPERATURE: 10.0 + seasonal + trend + noise, CYCLE: "year"})

# Plot: reads only df and the constants above
n_cycles = df[DATE].dt.year.nunique()
first_year = df[DATE].dt.year.min()
doy = df[DATE].dt.day_of_year.to_numpy(dtype=float)
cycle_idx = (df[DATE].dt.year - first_year).to_numpy(dtype=float)

# Archimedean spiral geometry (clockwise from top = Jan 1), earliest data at the center
frac = (doy - 1.0) / CYCLE_DAYS
theta = np.pi / 2.0 - 2 * np.pi * frac
r = R0 + (cycle_idx + frac) * SPACING
x_sp = r * np.cos(theta)
y_sp = r * np.sin(theta)

r_outer = R0 + n_cycles * SPACING
r_label = r_outer + 0.55

# Smoothed color channel removes daily-noise flicker; raw values stay in the hover text
smooth = df[TEMPERATURE].rolling(SMOOTH_DAYS, center=True, min_periods=1).mean()

fig = go.Figure()

# Circular ring guides at each cycle boundary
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

# Radial month dividers and labels
for m, mname in enumerate(MONTHS):
    mt = np.pi / 2.0 - 2 * np.pi * (m / len(MONTHS))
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
        font=dict(size=13, color=INK, family="Arial, sans-serif"),
        xanchor="center",
        yanchor="middle",
    )

# The spiral: one marker per observation, as wide as a line would be, so the markers
# fuse into a seamless ribbon whose color is continuous along the path
fig.add_trace(
    go.Scatter(
        x=x_sp,
        y=y_sp,
        mode="markers",
        marker=dict(
            size=6,
            color=smooth,
            colorscale=SEQ_MARKS,
            cmin=smooth.min(),
            cmax=smooth.max(),
            line=dict(width=0),
            showscale=True,
            colorbar=dict(
                title=dict(text=TEMPERATURE, font=dict(size=12, color=INK)),
                tickfont=dict(size=11, color=INK_SOFT),
                bgcolor=ELEVATED_BG,
                bordercolor=INK_SOFT,
                borderwidth=1,
                thickness=14,
                len=0.65,
                x=1.03,
            ),
        ),
        text=[f"{d:%b %d, %Y}: {t:.1f}°C" for d, t in zip(df[DATE], df[TEMPERATURE])],
        hovertemplate="%{text}<extra></extra>",
        showlegend=False,
    )
)

# Year labels at the Jan 1 position of each ring, with the cycle's average value
yearly_avg = df.groupby(df[DATE].dt.year)[TEMPERATURE].mean()
for k, (yr, avg) in enumerate(yearly_avg.items()):
    fig.add_annotation(
        x=0.25,
        y=R0 + k * SPACING + 0.12,
        text=f"<b>{yr}</b> · {avg:.1f}°",
        showarrow=False,
        font=dict(size=11, color=INK_MUTED, family="Arial, sans-serif"),
        xanchor="left",
        yanchor="bottom",
    )

# Trend callout below the title: first against last cycle average
change = yearly_avg.iloc[-1] - yearly_avg.iloc[0]
fig.add_annotation(
    x=0.5,
    y=1.0,
    xref="paper",
    yref="paper",
    text=f"{yearly_avg.index[0]} → {yearly_avg.index[-1]} avg: "
    f"{yearly_avg.iloc[0]:.1f}°C → {yearly_avg.iloc[-1]:.1f}°C ({change:+.1f}°C)",
    showarrow=False,
    font=dict(size=12, color=INK_SOFT, family="Arial, sans-serif"),
    xanchor="center",
    yanchor="bottom",
)

# Layout (square canvas for the circular chart)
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
    margin=dict(l=10, r=70, t=70, b=10),
    showlegend=False,
)

# Save: 600x600 @ scale=4 -> 2400x2400
fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
