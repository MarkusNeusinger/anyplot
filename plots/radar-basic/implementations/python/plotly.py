""" anyplot.ai
radar-basic: Basic Radar Chart
Library: plotly 7.1.0 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-02
"""

import os

import pandas as pd
import plotly.graph_objects as go


THEME = os.getenv("ANYPLOT_THEME", "light")

PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26, 26, 23, 0.10)" if THEME == "light" else "rgba(240, 239, 232, 0.10)"

# Imprint palette: all eight positions, one per series in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
COMPETENCY = "Competency"  # role: category
SCORES = ["Senior Developer", "Junior Developer"]  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("scores.csv")
df = pd.DataFrame(
    {
        COMPETENCY: ["Communication", "Technical Skills", "Teamwork", "Problem Solving", "Leadership", "Creativity"],
        SCORES[0]: [85, 92, 78, 88, 72, 80],
        SCORES[1]: [70, 65, 82, 68, 55, 75],
    }
)

# Plot: reads only df and the constants above
fig = go.Figure()
for i, name in enumerate(SCORES):
    color = IMPRINT_PALETTE[i]
    r, g, b = bytes.fromhex(color[1:])
    # Close the polygon by repeating the first point
    theta = [*df[COMPETENCY], df[COMPETENCY].iloc[0]]
    values = [*df[name], df[name].iloc[0]]
    fig.add_trace(
        go.Scatterpolar(
            r=values,
            theta=theta,
            fill="toself",
            fillcolor=f"rgba({r}, {g}, {b}, 0.25)",
            line={"color": color, "width": 3.5 if i == 0 else 2.5},
            marker={"size": 11, "color": color, "line": {"width": 1, "color": INK}},
            name=name,
            hovertemplate=f"<b>{name}</b><br>%{{theta}}: %{{r}}<extra></extra>",
        )
    )

fig.update_layout(
    autosize=False,
    width=600,
    height=600,
    title={
        "text": "radar-basic · python · plotly · anyplot.ai",
        "font": {"size": 20, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    polar={
        "bgcolor": PAGE_BG,
        "domain": {"x": [0.1, 0.9], "y": [0.1, 0.9]},
        "radialaxis": {
            "visible": True,
            "range": [0, 100],
            "tickvals": [20, 40, 60, 80, 100],
            "tickfont": {"size": 13, "color": INK_SOFT},
            "gridcolor": GRID,
            "linecolor": INK_SOFT,
            # Radial axis at 3 o'clock, in the gap between two spoke labels
            "angle": 0,
            "tickangle": 0,
            "side": "counterclockwise",
        },
        "angularaxis": {
            "rotation": 90,
            "direction": "clockwise",
            "tickfont": {"size": 16, "color": INK},
            "gridcolor": GRID,
            "linecolor": INK_SOFT,
        },
    },
    paper_bgcolor=PAGE_BG,
    font={"color": INK},
    showlegend=True,
    legend={
        "orientation": "h",
        "font": {"size": 13, "color": INK_SOFT},
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "x": 0.5,
        "y": 0.02,
        "xanchor": "center",
        "yanchor": "top",
    },
    margin={"l": 30, "r": 30, "t": 60, "b": 40},
)

# Square format: 2400 x 2400 px
fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
