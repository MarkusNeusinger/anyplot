"""anyplot.ai
scatter-matrix: Scatter Plot Matrix
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.10)" if THEME == "light" else "rgba(240,239,232,0.10)"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
VARIABLES = ["Temperature (°C)", "Humidity (%)", "Pressure (hPa)", "Wind Speed (m/s)"]  # role: variable_
TEMPERATURE, HUMIDITY, PRESSURE, WIND_SPEED = VARIABLES
REGION = "Region"  # role: group

# Data: replace this block with your own table, for example df = pd.read_csv("weather.csv")
np.random.seed(42)
n = 200
per_region = n // 3
df = pd.DataFrame(
    {
        REGION: np.repeat(["Coastal", "Mountain", "Desert"], per_region),
        TEMPERATURE: np.concatenate(
            [
                np.random.normal(18, 2.5, per_region),  # Coastal - moderate
                np.random.normal(12, 3.0, per_region),  # Mountain - cooler
                np.random.normal(28, 4.0, per_region),  # Desert - hot
            ]
        ),
        HUMIDITY: np.clip(
            np.concatenate(
                [
                    np.random.normal(72, 8, per_region),  # Coastal - high
                    np.random.normal(65, 10, per_region),  # Mountain - moderate
                    np.random.normal(35, 12, per_region),  # Desert - low
                ]
            ),
            0,
            100,  # relative humidity cannot exceed 100 %
        ),
        PRESSURE: np.concatenate(
            [
                np.random.normal(1013, 2, per_region),  # Coastal - sea level
                np.random.normal(950, 3, per_region),  # Mountain - high altitude
                np.random.normal(1010, 2, per_region),  # Desert
            ]
        ),
        WIND_SPEED: np.concatenate(
            [
                np.random.normal(4.5, 1.5, per_region),  # Coastal - breezy
                np.random.normal(6.0, 2.0, per_region),  # Mountain - stronger winds
                np.random.normal(3.5, 1.2, per_region),  # Desert - lighter winds
            ]
        ),
    }
)

# Plot: reads only df and the constants above
variables = list(VARIABLES)
n_vars = len(variables)
regions = list(df[REGION].unique())
region_colors = {r: IMPRINT_PALETTE[k % len(IMPRINT_PALETTE)] for k, r in enumerate(regions)}

# One shared range per variable, so a point lines up across its row and column
ranges = {}
for var in variables:
    lo, hi = df[var].min(), df[var].max()
    pad = (hi - lo) * 0.06
    ranges[var] = [lo - pad, hi + pad]

# Shared round bin edges per variable: Freedman-Diaconis width per region, median over regions,
# snapped to the nearest 1-2-5 step, so every region's bars compare in height
bins = {}
for var in variables:
    widths = []
    for _, rows in df.groupby(REGION, sort=False):
        values = rows[var].dropna()
        if len(values) > 1:
            q1, q3 = np.percentile(values, [25, 75])
            widths.append(2 * (q3 - q1) * len(values) ** (-1 / 3))
    raw = float(np.median(widths)) if widths else 0.0
    if not raw > 0:  # constant column or no spread: fall back to a tenth of the range
        raw = (df[var].max() - df[var].min()) / 10 or 1.0
    steps = np.array([m * 10.0**k for k in range(-6, 7) for m in (1, 2, 5)])
    size = float(steps[np.argmin(np.abs(np.log(steps / raw)))])
    bins[var] = dict(start=np.floor(df[var].min() / size) * size, end=np.ceil(df[var].max() / size) * size, size=size)

fig = make_subplots(rows=n_vars, cols=n_vars, horizontal_spacing=0.04, vertical_spacing=0.04)

for i, var_y in enumerate(variables):
    for j, var_x in enumerate(variables):
        row, col = i + 1, j + 1
        for region, rows in df.groupby(REGION, sort=False):
            if i == j:
                trace = go.Histogram(
                    x=rows[var_x],
                    name=str(region),
                    marker=dict(color=region_colors[region]),
                    opacity=0.75,
                    xbins=bins[var_x],
                    showlegend=(i == 0),
                    legendgroup=str(region),
                )
            else:
                trace = go.Scatter(
                    x=rows[var_x],
                    y=rows[var_y],
                    mode="markers",
                    name=str(region),
                    marker=dict(color=region_colors[region], size=4, opacity=0.7, line=dict(width=0.3, color=PAGE_BG)),
                    showlegend=False,
                    legendgroup=str(region),
                )
            fig.add_trace(trace, row=row, col=col)

        fig.update_xaxes(range=ranges[var_x], row=row, col=col)
        if i == j:
            fig.update_yaxes(showticklabels=False, row=row, col=col)
        else:
            fig.update_yaxes(range=ranges[var_y], row=row, col=col)
        if i == n_vars - 1:
            fig.update_xaxes(title_text=var_x, title_font=dict(size=10, color=INK), title_standoff=4, row=row, col=col)
        if j == 0:
            fig.update_yaxes(title_text=var_y, title_font=dict(size=10, color=INK), title_standoff=4, row=row, col=col)

# Style
title = "scatter-matrix · python · plotly · anyplot.ai"
fig.update_layout(
    autosize=False,
    title=dict(text=title, font=dict(size=17, color=INK), x=0.5, xanchor="center", y=0.975, yanchor="top"),
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font=dict(size=9, color=INK),
    legend=dict(
        orientation="h",
        bgcolor=ELEVATED_BG,
        bordercolor=INK_SOFT,
        borderwidth=1,
        font=dict(size=10, color=INK_SOFT),
        title=dict(text=REGION, font=dict(size=10, color=INK)),
        xanchor="center",
        x=0.5,
        yanchor="bottom",
        y=1.01,
    ),
    showlegend=True,
    barmode="overlay",
    margin=dict(l=62, r=20, t=88, b=52),
)
axis_style = dict(
    tickfont=dict(size=8, color=INK_SOFT),
    nticks=3,
    showgrid=True,
    gridwidth=1,
    gridcolor=GRID,
    linecolor=INK_SOFT,
    zeroline=False,
)
fig.update_xaxes(**axis_style)
fig.update_yaxes(**axis_style)

fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
