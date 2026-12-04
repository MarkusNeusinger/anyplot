"""anyplot.ai
spiral-timeseries: Spiral Time Series Chart
Library: plotly 6.9.0 | Python 3.13.15
Quality: pending | Updated: 2026-08-18
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.colors import sample_colorscale


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.10)" if THEME == "light" else "rgba(240,239,232,0.10)"

# Imprint palette (single series here; the ribbon uses the continuous marks ramp below)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Continuous data: Imprint single-polarity ramp for colored lines (marks stops)
SEQ_MARKS = (
    [[0.0, "#009E73"], [0.687, "#024582"], [1.0, "#351E45"]]
    if THEME == "light"
    else [[0.0, "#6F7E20"], [0.21, "#009E73"], [1.0, "#CDD9FF"]]
)

# Constants
CYCLE_DAYS = 365.25  # one revolution = one year
SPACING = 2.0  # radial gap between revolutions (Archimedean spiral)
R0 = 1.2  # radius where the first observation starts
NBINS = 60  # color steps along the ramp
SMOOTH_DAYS = 15  # rolling window for the color channel
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# Columns: set these to your table's column names
DATE = "Date"  # role: date
TEMPERATURE = "Temperature (°C)"  # role: value
CYCLE_PERIOD = "Cycle period"  # role: cycle_period

# Data: replace this block with your own table, for example df = pd.read_csv("temperatures.csv")
np.random.seed(42)
dates = pd.date_range("2019-01-01", "2023-12-31", freq="D")
seasonal = -12.0 * np.cos(2 * np.pi * dates.day_of_year.values / CYCLE_DAYS)  # cold Jan, warm Jul
trend = (dates.year - 2019).values * 0.4  # gradual multi-year warming signal
noise = np.random.normal(0, 1.8, len(dates))
df = pd.DataFrame({DATE: dates, TEMPERATURE: 10.0 + seasonal + trend + noise, CYCLE_PERIOD: "year"})

# Plot: reads only df and the constants above
df = df.sort_values(DATE).reset_index(drop=True)
dates = pd.to_datetime(df[DATE])
temperature = df[TEMPERATURE].to_numpy(dtype=float)
n = len(df)

cycle = (dates.dt.year - dates.dt.year.min()).to_numpy(dtype=float)
n_cycles = int(cycle.max()) + 1
frac = (dates.dt.day_of_year.to_numpy(dtype=float) - 1.0) / CYCLE_DAYS

# Archimedean spiral geometry (clockwise from top = start of the cycle)
theta = np.pi / 2.0 - 2 * np.pi * frac
r = R0 + (cycle + frac) * SPACING
x_sp = r * np.cos(theta)
y_sp = r * np.sin(theta)

r_outer = R0 + n_cycles * SPACING  # outer boundary (end of the last cycle)
r_label = r_outer + 0.55  # month-label ring

# Smoothed color channel removes daily-noise flicker; raw daily values stay in hover text.
smooth_temp = pd.Series(temperature).rolling(SMOOTH_DAYS, center=True, min_periods=1).mean()
smooth_temp = smooth_temp.fillna(smooth_temp.mean()).to_numpy()
tmin = float(np.floor(np.nanmin(smooth_temp) / 5.0) * 5.0)
tmax = float(np.ceil(np.nanmax(smooth_temp) / 5.0) * 5.0)
tmax = max(tmax, tmin + 5.0)
bin_idx = np.clip(((smooth_temp - tmin) / (tmax - tmin) * NBINS).astype(int), 0, NBINS - 1)
run_breaks = np.flatnonzero(np.diff(bin_idx) != 0)
run_starts = np.concatenate(([0], run_breaks + 1))
# each run's end coincides with the next run's start so adjacent line traces
# share a literal vertex, otherwise separately capped traces leave notches
run_ends = np.concatenate((run_breaks + 1, [n - 1]))
run_colors = sample_colorscale(SEQ_MARKS, [(bin_idx[s] + 0.5) / NBINS for s in run_starts])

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
for m, mname in enumerate(MONTHS):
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

# 3. Temperature-colored ribbon: one line per constant-color run
for start, end, color in zip(run_starts, run_ends, run_colors):
    fig.add_trace(
        go.Scatter(
            x=x_sp[start : end + 1],
            y=y_sp[start : end + 1],
            mode="lines",
            line=dict(color=color, width=6, shape="linear"),
            hoverinfo="skip",
            showlegend=False,
        )
    )

# 4. Invisible per-day markers carry the hover tooltips (raw, unsmoothed temperature)
fig.add_trace(
    go.Scatter(
        x=x_sp,
        y=y_sp,
        mode="markers",
        marker=dict(size=8, color="rgba(0,0,0,0)"),
        text=[f"{d.strftime('%b %d, %Y')}: {t:.1f}°C" for d, t in zip(dates, temperature)],
        hovertemplate="%{text}<extra></extra>",
        showlegend=False,
    )
)

# 4b. Zero-size dummy trace: draws the colorbar for the ribbon's temperature scale
fig.add_trace(
    go.Scatter(
        x=[None],
        y=[None],
        mode="markers",
        marker=dict(
            size=0.1,
            color=[tmin, tmax],
            colorscale=SEQ_MARKS,
            cmin=tmin,
            cmax=tmax,
            showscale=True,
            colorbar=dict(
                title=dict(text=TEMPERATURE, font=dict(size=12, color=INK)),
                tickfont=dict(size=10, color=INK_SOFT),
                tickvals=np.linspace(tmin, tmax, 7),
                bgcolor=ELEVATED_BG,
                bordercolor=INK_SOFT,
                borderwidth=1,
                thickness=14,
                len=0.65,
                x=1.03,
            ),
        ),
        hoverinfo="skip",
        showlegend=False,
    )
)

# 5. Cycle labels at the start of each revolution, with each cycle's mean
cycle_year = dates.dt.year.to_numpy()
cycle_mean = pd.Series(temperature).groupby(cycle_year).mean()
for k, (yr, mean) in enumerate(cycle_mean.items()):
    fig.add_annotation(
        x=0.0,
        y=R0 + k * SPACING + 0.12,
        text=f"<b>{yr}</b> · {mean:.1f}°C",
        showarrow=False,
        font=dict(size=10, color=INK_MUTED, family="Arial, sans-serif"),
        xanchor="center",
        yanchor="bottom",
        bgcolor=PAGE_BG,
        borderpad=3,
    )

# 6. Trend callout in the top margin, clear of the spiral
if n_cycles > 1:
    first_mean, last_mean = cycle_mean.iloc[0], cycle_mean.iloc[-1]
    fig.add_annotation(
        x=0.5,
        y=1.0,
        xref="paper",
        yref="paper",
        yshift=8,
        text=(
            f"{cycle_mean.index[0]} → {cycle_mean.index[-1]} avg: "
            f"{first_mean:.1f}°C → {last_mean:.1f}°C ({last_mean - first_mean:+.1f}°C)"
        ),
        showarrow=False,
        font=dict(size=11, color=INK_SOFT, family="Arial, sans-serif"),
        xanchor="center",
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
    margin=dict(l=10, r=60, t=85, b=10),
    showlegend=False,
)

# Save: 600x600 @ scale=4 -> 2400x2400 (canonical square target)
fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
