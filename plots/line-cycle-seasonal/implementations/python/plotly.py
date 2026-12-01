"""anyplot.ai
line-cycle-seasonal: Cycle Plot (Seasonal Subseries)
Library: plotly 6.8.0 | Python 3.13.13
Quality: pending | Created: 2026-06-15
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
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
GAP = 4  # empty x positions between two seasonal groups

# Columns: set these to your table's column names
MONTH = "Month"  # role: season
YEAR = "Year"  # role: cycle
TEMPERATURE = "Temperature (°C)"  # role: value

# Data: monthly average temperature (°C) at a northern-hemisphere city, 2000-2019
# Replace this block with your own table, for example df = pd.read_csv("temperatures.csv")
np.random.seed(42)
months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
base_temps = [-3.0, -1.0, 4.5, 11.0, 16.5, 21.0, 23.5, 22.0, 16.5, 10.0, 4.0, -1.5]
warming_rate = 0.05  # °C per year, slight long-term warming trend
rows = []
for month, base in zip(months, base_temps, strict=True):
    for y_idx in range(20):
        rows.append(
            {MONTH: month, YEAR: 2000 + y_idx, TEMPERATURE: base + warming_rate * y_idx + np.random.normal(0, 1.2)}
        )
df = pd.DataFrame(rows)

# Plot
n_cycles = int(df.groupby(MONTH, sort=False)[YEAR].count().max())
group_w = n_cycles
fig = go.Figure()

tick_vals = []
tick_text = []
for m, (month, mdf) in enumerate(df.groupby(MONTH, sort=False)):
    mdf = mdf.sort_values(YEAR)
    x_vals = [m * (group_w + GAP) + k for k in range(len(mdf))]
    y_vals = mdf[TEMPERATURE].to_numpy()
    mean_val = float(np.nanmean(y_vals))
    tick_vals.append(m * (group_w + GAP) + (len(mdf) - 1) / 2)
    tick_text.append(month)

    # Within-season chronological subseries line
    fig.add_trace(
        go.Scatter(
            x=x_vals,
            y=y_vals,
            mode="lines+markers",
            line={"color": IMPRINT_PALETTE[0], "width": 1.5},
            marker={"color": IMPRINT_PALETTE[0], "size": 5},
            opacity=0.9,
            customdata=mdf[YEAR],
            hovertemplate=f"{YEAR}: %{{customdata}}<br>{TEMPERATURE}: %{{y:.1f}}<extra></extra>",
            showlegend=(m == 0),
            name="Annual values",
        )
    )

    # Horizontal mean reference line: the key visual for comparing seasonal levels
    fig.add_trace(
        go.Scatter(
            x=[x_vals[0], x_vals[-1]],
            y=[mean_val, mean_val],
            mode="lines",
            line={"color": IMPRINT_PALETTE[1], "width": 4.5},
            hovertemplate=f"{month} mean: %{{y:.1f}}<extra></extra>",
            showlegend=(m == 0),
            name="Monthly mean",
        )
    )

# Subtle vertical dividers between month groups
shapes = [
    {
        "type": "line",
        "x0": m * (group_w + GAP) - GAP / 2,
        "x1": m * (group_w + GAP) - GAP / 2,
        "y0": 0,
        "y1": 1,
        "yref": "paper",
        "line": {"color": INK_SOFT, "width": 1, "dash": "dot"},
    }
    for m in range(1, len(tick_vals))
]

title = "line-cycle-seasonal · python · plotly · anyplot.ai"

fig.update_layout(
    autosize=False,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    margin={"l": 80, "r": 40, "t": 80, "b": 60},
    title={"text": title, "font": {"size": 16, "color": INK}, "x": 0.01, "xanchor": "left"},
    xaxis={
        "tickvals": tick_vals,
        "ticktext": tick_text,
        "title": {"text": MONTH, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "showgrid": False,
        "linecolor": INK_SOFT,
        "zeroline": False,
    },
    yaxis={
        "title": {"text": TEMPERATURE, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "gridcolor": GRID,
        "linecolor": INK_SOFT,
        "zerolinecolor": GRID,
        "showgrid": True,
    },
    legend={
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "font": {"color": INK_SOFT, "size": 10},
        "x": 0.01,
        "y": 0.99,
        "xanchor": "left",
        "yanchor": "top",
    },
    shapes=shapes,
)

fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
