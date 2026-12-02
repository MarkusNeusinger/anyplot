"""anyplot.ai
errorbar-basic: Basic Error Bar Plot
Library: plotly 6.8.0 | Python 3.13.14
Quality: pending | Updated: 2026-06-30
"""

import os

import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
GROUP = "Experimental Group"  # role: x
RESPONSE = "Response (mg/dL)"  # role: y
ERROR_UP = "Upper error (mg/dL)"  # role: error
ERROR_DOWN = "Lower error (mg/dL)"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("trial.csv")
# Clinical trial response with asymmetric 95% confidence intervals
df = pd.DataFrame(
    {
        GROUP: ["Control", "Treatment A", "Treatment B", "Treatment C", "Treatment D", "Treatment E"],
        RESPONSE: [42.3, 51.7, 63.2, 47.8, 72.4, 58.9],
        ERROR_UP: [5.4, 7.8, 4.1, 9.3, 3.6, 6.5],
        ERROR_DOWN: [4.1, 6.2, 3.8, 7.9, 4.7, 5.1],
    }
)

# Plot: reads only df and the constants above
# Red is kept for loss or error meaning, so neutral groups skip it
GROUP_COLORS = [c for c in IMPRINT_PALETTE if c != "#AE3030"]
low = (df[RESPONSE] - df[ERROR_DOWN]).min()
high = (df[RESPONSE] + df[ERROR_UP]).max()
pad = (high - low) * 0.08

fig = go.Figure()
for i, row in df.iterrows():
    color = GROUP_COLORS[i % len(GROUP_COLORS)]
    fig.add_trace(
        go.Scatter(
            x=[row[GROUP]],
            y=[row[RESPONSE]],
            mode="markers",
            marker={"size": 20, "color": color, "line": {"color": PAGE_BG, "width": 2}},
            error_y={
                "type": "data",
                "symmetric": False,
                "array": [row[ERROR_UP]],
                "arrayminus": [row[ERROR_DOWN]],
                "thickness": 3,
                "width": 12,
                "color": color,
            },
            name=row[GROUP],
            hovertemplate=(
                f"<b>{row[GROUP]}</b><br>{RESPONSE}: %{{y:.1f}}<br>"
                f"Interval: [{row[RESPONSE] - row[ERROR_DOWN]:.1f}, {row[RESPONSE] + row[ERROR_UP]:.1f}]"
                "<extra></extra>"
            ),
        )
    )

fig.update_layout(
    autosize=False,
    title={
        "text": "Clinical Response by Group · errorbar-basic · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    xaxis={
        "title": {"text": GROUP, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "showgrid": False,
        "linecolor": INK_SOFT,
        "zeroline": False,
        "ticks": "",
    },
    yaxis={
        "title": {"text": RESPONSE, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "gridcolor": GRID,
        "gridwidth": 1,
        "linecolor": INK_SOFT,
        "zeroline": False,
        "range": [low - pad, high + pad],
        "ticks": "",
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    margin={"l": 80, "r": 40, "t": 60, "b": 60},
    showlegend=False,
    hoverlabel={"bgcolor": PAGE_BG, "bordercolor": INK_SOFT, "font": {"color": INK, "size": 10}},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
