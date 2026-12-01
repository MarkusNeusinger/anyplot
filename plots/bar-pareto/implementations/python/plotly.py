""" anyplot.ai
bar-pareto: Pareto Chart with Cumulative Line
Library: plotly 7.1.0 | Python 3.14.10
Quality: 88/100 | Updated: 2026-12-01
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
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: position 1 for the Vital Few bars, position 2 for the cumulative line
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]
LINE = IMPRINT_PALETTE[1]

# Constants
THRESHOLD = 80  # the 80/20 rule of a Pareto chart, in percent of the total

# Columns: set these to your table's column names
DEFECT = "Defect Type"  # role: category
COUNT = "Frequency"  # role: count
CUMULATIVE = "Cumulative Percentage (%)"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("defects.csv")
df = pd.DataFrame(
    {
        DEFECT: [
            "Scratches",
            "Dents",
            "Misalignment",
            "Cracks",
            "Discoloration",
            "Burrs",
            "Warping",
            "Contamination",
            "Chipping",
            "Porosity",
        ],
        COUNT: [142, 118, 87, 64, 53, 38, 29, 21, 15, 9],
    }
)

# Plot
df = df.sort_values(COUNT, ascending=False, ignore_index=True)
df[CUMULATIVE] = df[COUNT].cumsum() / df[COUNT].sum() * 100
threshold_idx = int(np.searchsorted(df[CUMULATIVE], THRESHOLD, side="right")) + 1
vital, trivial = df.iloc[:threshold_idx], df.iloc[threshold_idx:]

fig = go.Figure()

# Vital Few bars (Imprint brand green — categories driving 80% of defects)
fig.add_trace(
    go.Bar(x=vital[DEFECT], y=vital[COUNT], marker={"color": BRAND, "line": {"width": 0}}, name="Vital Few", yaxis="y")
)

# Trivial Many bars (muted — lower-priority defect categories)
fig.add_trace(
    go.Bar(
        x=trivial[DEFECT],
        y=trivial[COUNT],
        marker={"color": INK_MUTED, "line": {"width": 0}},
        name="Trivial Many",
        yaxis="y",
    )
)

# Cumulative percentage line (Imprint position 2)
fig.add_trace(
    go.Scatter(
        x=df[DEFECT],
        y=df[CUMULATIVE],
        mode="lines+markers+text",
        marker={"size": 14, "color": LINE, "line": {"width": 2.5, "color": PAGE_BG}},
        line={"width": 3.5, "color": LINE, "shape": "linear"},
        text=[f"{v:.0f}%" if i == threshold_idx - 1 else "" for i, v in enumerate(df[CUMULATIVE])],
        textposition="top center",
        textfont={"size": 12, "color": INK},
        name="Cumulative %",
        yaxis="y2",
    )
)

# 80% reference line
fig.add_hline(y=THRESHOLD, line={"color": INK_SOFT, "width": 2, "dash": "dot"}, yref="y2")
fig.add_annotation(
    x=0.99,
    y=THRESHOLD,
    xref="paper",
    yref="y2",
    text=f"<b>{THRESHOLD}% threshold</b>",
    showarrow=False,
    font={"size": 12, "color": INK_SOFT},
    xanchor="right",
    yanchor="bottom",
    yshift=6,
)

# Vital few region shading (subtle green tint)
fig.add_vrect(x0=-0.5, x1=threshold_idx - 0.5, fillcolor="rgba(0,158,115,0.06)", line_width=0, layer="below")

# Value labels on top 3 bars
for _, row in df.head(3).iterrows():
    fig.add_annotation(
        x=row[DEFECT],
        y=row[COUNT],
        text=f"<b>{row[COUNT]}</b>",
        showarrow=False,
        font={"size": 12, "color": BRAND},
        yshift=12,
    )

title = "bar-pareto · python · plotly · anyplot.ai"

# Style
fig.update_layout(
    autosize=False,
    title={"text": title, "font": {"size": 16, "color": INK}, "x": 0.5, "xanchor": "center", "y": 0.97},
    xaxis={
        "title": {"text": DEFECT, "font": {"size": 12, "color": INK}, "standoff": 15},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "showline": False,
        "showgrid": False,
    },
    yaxis={
        "title": {"text": COUNT, "font": {"size": 12, "color": INK}, "standoff": 10},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "showgrid": True,
        "gridcolor": GRID,
        "gridwidth": 1,
        "zeroline": False,
        "showline": False,
    },
    yaxis2={
        "title": {"text": CUMULATIVE, "font": {"size": 12, "color": INK}, "standoff": 10},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "overlaying": "y",
        "side": "right",
        "range": [0, 108],
        "tickmode": "array",
        "tickvals": [0, 20, 40, 60, 80, 100],
        "showgrid": False,
        "ticksuffix": "%",
        "zeroline": False,
        "linecolor": INK_SOFT,
    },
    legend={
        "font": {"size": 10, "color": INK_SOFT},
        "x": 0.68,
        "y": 0.35,
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
    },
    bargap=0.12,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    margin={"t": 80, "b": 60, "l": 80, "r": 90},
    barmode="overlay",
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
