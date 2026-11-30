""" anyplot.ai
line-load-duration: Load Duration Curve for Energy Systems
Library: plotly 7.1.0 | Python 3.14.10
Quality: 85/100 | Updated: 2026-11-30
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens (Imprint palette — see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette — semantic assignment: green=base (always-on), blue=intermediate, red=peak
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
COLOR_BASE = IMPRINT_PALETTE[0]  # stable, always-on base load
COLOR_INTERMEDIATE = IMPRINT_PALETTE[2]  # intermediate cycling load
COLOR_PEAK = IMPRINT_PALETTE[4]  # high-cost peak demand spikes

# Constants: generation capacity tiers of the sample utility (MW)
BASE_CAPACITY = 550
INTERMEDIATE_CAPACITY = 900
PEAK_CAPACITY = 1150

# Columns: set these to your table's column names
HOUR = "Hours (ranked by load, descending)"  # role: hour
LOAD = "Power Demand (MW)"  # role: load_mw

# Data: replace this block with your own table, for example df = pd.read_csv("load.csv")
# (one row per hour, load sorted from highest to lowest)
np.random.seed(42)
hours = np.arange(8760)
hour_of_day = hours % 24
day_of_year = hours // 24

seasonal = 200 * np.sin(2 * np.pi * (day_of_year - 30) / 365)
daily_cycle = 250 * np.sin(2 * np.pi * (hour_of_day - 6) / 24) + 150 * np.sin(4 * np.pi * (hour_of_day - 6) / 24)
peak_factor = np.where(
    (day_of_year > 150) & (day_of_year < 250) & (hour_of_day > 12) & (hour_of_day < 18),
    np.random.uniform(100, 300, 8760),
    0,
)
noise = np.random.normal(0, 30, 8760)

load_raw = 400 + seasonal + daily_cycle + peak_factor + noise + 400
ranked = np.sort(load_raw)[::-1]
ranked = 350 + (ranked - ranked.min()) / (ranked.max() - ranked.min()) * 900
df = pd.DataFrame({HOUR: hours, LOAD: ranked})

# Plot: reads only df and the constants above
n_hours = len(df)
hours = df[HOUR].to_numpy()
load_mw = df[LOAD].to_numpy()
load_max = np.nanmax(load_mw)

# Hour indices where load crosses each threshold
peak_hours = np.searchsorted(-load_mw, -PEAK_CAPACITY)
intermediate_hours = np.searchsorted(-load_mw, -INTERMEDIATE_CAPACITY)

# Total energy (area under curve) in GWh
total_energy_gwh = np.trapezoid(load_mw) / 1000

fig = go.Figure()


# Fill regions, bottom to top: (upper edge, lower edge, fill color, name)
regions = [
    # Base load (rightmost — always-on generation)
    (np.minimum(load_mw, BASE_CAPACITY), np.zeros(n_hours), "rgba(0,158,115,0.22)", "Base Load"),
    # Intermediate load (between base and intermediate capacity)
    (
        np.clip(load_mw, BASE_CAPACITY, INTERMEDIATE_CAPACITY),
        np.full(n_hours, BASE_CAPACITY),
        "rgba(68,103,163,0.30)",
        "Intermediate Load",
    ),
    # Peak load (leftmost — brief spikes), stronger on the dark page
    (
        np.maximum(load_mw, INTERMEDIATE_CAPACITY),
        np.full(n_hours, INTERMEDIATE_CAPACITY),
        "rgba(174,48,48,0.32)" if THEME == "light" else "rgba(174,48,48,0.50)",
        "Peak Load",
    ),
]
for upper, lower, fill_color, name in regions:
    fig.add_trace(
        go.Scatter(
            x=np.concatenate([hours, hours[::-1]]),
            y=np.concatenate([upper, lower]),
            fill="toself",
            fillcolor=fill_color,
            line={"width": 0},
            name=name,
            hoverinfo="skip",
        )
    )

# Main load duration curve
fig.add_trace(
    go.Scatter(
        x=hours,
        y=load_mw,
        mode="lines",
        line={"color": INK, "width": 2.5},
        name="Load Duration Curve",
        hovertemplate="<b>Hour %{x:,}</b><br>Load: %{y:.0f} MW<extra></extra>",
    )
)

# Horizontal dashed capacity tier lines — annotations on right to avoid y-axis crowding
for capacity, label, color, position in [
    (PEAK_CAPACITY, f"Peak Capacity ({PEAK_CAPACITY} MW)", COLOR_PEAK, "top right"),
    (INTERMEDIATE_CAPACITY, f"Intermediate ({INTERMEDIATE_CAPACITY} MW)", COLOR_INTERMEDIATE, "top right"),
    # Base label sits at the left end, where the curve is far above the line
    (BASE_CAPACITY, f"Base Capacity ({BASE_CAPACITY} MW)", COLOR_BASE, "top left"),
]:
    fig.add_hline(
        y=capacity,
        line_dash="dash",
        line_color=color,
        line_width=1.5,
        annotation_text=label,
        annotation_position=position,
        annotation_font={"size": 12, "color": color},
    )

# Region labels placed within each zone
fig.add_annotation(
    x=n_hours * 0.045,
    y=(PEAK_CAPACITY + INTERMEDIATE_CAPACITY) / 2 - 15,
    text="<b>Peak</b>",
    showarrow=False,
    font={"size": 14, "color": COLOR_PEAK},
)
fig.add_annotation(
    x=(peak_hours + intermediate_hours) // 2,
    y=(INTERMEDIATE_CAPACITY + BASE_CAPACITY) / 2 + 30,
    text="<b>Intermediate</b>",
    showarrow=False,
    font={"size": 14, "color": COLOR_INTERMEDIATE},
)
fig.add_annotation(
    x=n_hours * 0.74,
    y=BASE_CAPACITY / 2 + 30,
    text="<b>Base Load</b>",
    showarrow=False,
    font={"size": 14, "color": COLOR_BASE},
)

# Total energy annotation (mid-left area, clear of legend and capacity lines)
fig.add_annotation(
    x=n_hours * 0.43,
    y=BASE_CAPACITY + 0.2 * (INTERMEDIATE_CAPACITY - BASE_CAPACITY),
    text=f"Total Energy: {total_energy_gwh:,.0f} GWh/year",
    showarrow=False,
    font={"size": 12, "color": INK_SOFT},
    bordercolor=INK_SOFT,
    borderwidth=1,
    borderpad=5,
    bgcolor=ELEVATED_BG,
)

# Layout
title = "line-load-duration · python · plotly · anyplot.ai"
fig.update_layout(
    autosize=False,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    title={"text": title, "font": {"size": 16, "color": INK}, "x": 0.5, "xanchor": "center"},
    xaxis={
        "title": {"text": HOUR, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "showgrid": False,
        "range": [0, n_hours],
        "tickvals": [*range(0, n_hours, 2000), n_hours],
        "tickformat": ",d",
        "linecolor": INK_SOFT,
        "zerolinecolor": INK_SOFT,
    },
    yaxis={
        "title": {"text": LOAD, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "showgrid": True,
        "gridwidth": 1,
        "gridcolor": GRID,
        "linecolor": INK_SOFT,
        "zerolinecolor": INK_SOFT,
        "range": [0, load_max * 1.12],
    },
    legend={
        "x": 0.3,
        "y": 0.36,
        "yanchor": "top",
        "font": {"size": 10, "color": INK_SOFT},
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
    },
    margin={"l": 80, "r": 60, "t": 80, "b": 60},
    hovermode="x",
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
