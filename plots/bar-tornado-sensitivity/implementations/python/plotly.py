"""anyplot.ai
bar-tornado-sensitivity: Tornado Diagram for Sensitivity Analysis
Library: plotly 7.1.0 | Python 3.14.11
Quality: pending | Updated: 2027-01-02
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens (Imprint palette + adaptive chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette — semantic: green = high/upside, blue = low/downside
_HIGH_RGB = "0,158,115"  # #009E73 — Imprint position 1, brand green
_LOW_RGB = "68,103,163"  # #4467A3 — Imprint position 3, blue

# Columns: set these to your table's column names
PARAMETER = "Parameter"  # role: parameter
LOW_VALUE = "NPV at low scenario ($M)"  # role: low_value
HIGH_VALUE = "NPV at high scenario ($M)"  # role: high_value
BASE_VALUE = "NPV at base case ($M)"  # role: base_value

# Data: replace this block with your own table, for example df = pd.read_csv("sensitivity.csv")
df = pd.DataFrame(
    {
        PARAMETER: [
            "Discount Rate",
            "Revenue Growth",
            "Initial Investment",
            "Operating Costs",
            "Tax Rate",
            "Terminal Value",
            "Working Capital",
            "Salvage Value",
        ],
        LOW_VALUE: [16.2, 8.0, 14.7, 15.3, 14.3, 10.3, 13.5, 12.0],
        HIGH_VALUE: [9.1, 16.0, 10.1, 10.5, 11.3, 15.6, 11.8, 13.2],
        BASE_VALUE: [12.5] * 8,
    }
)

# Plot: reads only df and the constants above
# Sort by total range — widest bar at top, narrowest at bottom (tornado shape)
table = df.assign(swing=(df[HIGH_VALUE] - df[LOW_VALUE]).abs()).sort_values("swing", kind="stable")
parameters = table[PARAMETER].tolist()
low_values = table[LOW_VALUE].to_numpy()
high_values = table[HIGH_VALUE].to_numpy()
total_range = table["swing"].to_numpy()
base_npv = float(df[BASE_VALUE].iloc[0])

# Deltas from base case (bar width/direction)
low_deltas = low_values - base_npv
high_deltas = high_values - base_npv

# Gradient opacity by influence rank — more vivid = wider bar = stronger driver
n = len(parameters)
low_colors = [f"rgba({_LOW_RGB},{0.50 + 0.50 * i / max(n - 1, 1):.2f})" for i in range(n)]
high_colors = [f"rgba({_HIGH_RGB},{0.50 + 0.50 * i / max(n - 1, 1):.2f})" for i in range(n)]

# Axis limits from the data, with room for the outside value labels
lo, hi = np.nanmin([low_values, high_values]), np.nanmax([low_values, high_values])
pad = 0.15 * (hi - lo)

fig = go.Figure()

# Legend-only swatches at full opacity (the bars fade with rank, so their own first point would be dim)
for legend_name, legend_rgb in (("Low Scenario", _LOW_RGB), ("High Scenario", _HIGH_RGB)):
    fig.add_trace(
        go.Bar(
            y=[parameters[0]],
            x=[0],
            base=base_npv,
            orientation="h",
            name=legend_name,
            marker={"color": f"rgb({legend_rgb})", "line": {"width": 0}},
            hoverinfo="skip",
        )
    )

fig.add_trace(
    go.Bar(
        y=parameters,
        x=low_deltas,
        base=base_npv,
        orientation="h",
        showlegend=False,
        name="Low Scenario",
        marker={"color": low_colors, "line": {"width": 0}},
        text=[f"${v:.1f}M" for v in low_values],
        textposition="outside",
        textfont={"size": 11, "color": INK_SOFT},
        cliponaxis=False,
        customdata=low_deltas,
        hovertemplate="%{y}<br>Low: %{text}<br>Change: %{customdata:+.1f}M<extra></extra>",
    )
)

fig.add_trace(
    go.Bar(
        y=parameters,
        x=high_deltas,
        base=base_npv,
        orientation="h",
        showlegend=False,
        name="High Scenario",
        marker={"color": high_colors, "line": {"width": 0}},
        text=[f"${v:.1f}M" for v in high_values],
        textposition="outside",
        textfont={"size": 11, "color": INK_SOFT},
        cliponaxis=False,
        customdata=high_deltas,
        hovertemplate="%{y}<br>High: %{text}<br>Change: %{customdata:+.1f}M<extra></extra>",
    )
)

# Base case reference line
fig.add_vline(x=base_npv, line={"color": INK_MUTED, "width": 1.5, "dash": "dot"})

# Base case label above reference line
fig.add_annotation(
    x=base_npv,
    y=1.0,
    yref="paper",
    text=f"Base: <b>${base_npv}M</b>",
    showarrow=False,
    font={"size": 10, "color": INK_SOFT},
    yshift=14,
    xanchor="center",
)

# Largest swing annotation — top driver highlighted for the reader
fig.add_annotation(
    x=max(high_values[-1], low_values[-1]) + 0.35,
    y=parameters[-1],
    text=f"<b>Largest swing: ${total_range[-1]:.1f}M</b>",
    showarrow=False,
    xanchor="left",
    font={"size": 10, "color": INK_SOFT},
    yshift=20,
)

title_text = "bar-tornado-sensitivity · python · plotly · anyplot.ai"
title_size = round(16 * min(1.0, 67 / len(title_text)))  # 54 chars < 67, stays 16

fig.update_layout(
    autosize=False,
    title={
        "text": title_text,
        "font": {"size": title_size, "color": INK, "family": "Arial, sans-serif"},
        "x": 0.5,
        "xanchor": "center",
    },
    xaxis={
        "title": {"text": "Net Present Value ($M)", "font": {"size": 12, "color": INK}, "standoff": 15},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "tickprefix": "$",
        "ticksuffix": "M",
        "range": [lo - pad, hi + pad],
        "showgrid": True,
        "gridcolor": GRID,
        "gridwidth": 1,
        "zeroline": False,
        "showline": False,
        "mirror": False,
    },
    yaxis={
        "tickfont": {"size": 10, "color": INK_SOFT},
        "showgrid": False,
        "automargin": True,
        "showline": False,
        "mirror": False,
    },
    barmode="overlay",
    bargap=0.25,
    legend={
        "font": {"size": 10, "color": INK_SOFT},
        "orientation": "h",
        "yanchor": "bottom",
        "y": 1.02,
        "xanchor": "left",
        "x": 0.0,
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "itemsizing": "constant",
    },
    margin={"l": 10, "r": 50, "t": 90, "b": 60},
    plot_bgcolor=PAGE_BG,
    paper_bgcolor=PAGE_BG,
    font={"color": INK},
)

# Save — theme-suffixed PNG + interactive HTML
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
