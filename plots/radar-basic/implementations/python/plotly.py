"""anyplot.ai
radar-basic: Basic Radar Chart
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import math
import os

import pandas as pd
import plotly.graph_objects as go


THEME = os.getenv("ANYPLOT_THEME", "light")

PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26, 26, 23, 0.14)" if THEME == "light" else "rgba(240, 239, 232, 0.14)"

# Imprint palette: all eight positions, one per series in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
CRITERION = "Criterion"  # role: category
MENUS = ["Cooked at the school", "Delivered meals"]  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("menus.csv")
df = pd.DataFrame(
    {
        CRITERION: ["Vegetables", "Fruit", "Whole grains", "Pulses", "Variety", "Low sugar", "Low salt"],
        MENUS[0]: [8.5, 7.5, 7.0, 6.5, 8.0, 5.5, 6.0],
        MENUS[1]: [5.0, 6.0, 4.5, 3.5, 6.5, 7.0, 8.5],
    }
)

# Plot: reads only df and the constants above
ring_top = 2 * math.ceil(df[MENUS].max().max() / 2)
ring_values = list(range(2, ring_top + 1, 2))
# Put the ring numbers on the line between the first two spokes, clear of every outline
number_angle = 90 - 180 / len(df)

fig = go.Figure()
for i, name in enumerate(MENUS):
    color = IMPRINT_PALETTE[i]
    r, g, b = bytes.fromhex(color[1:])
    # Close the polygon by repeating the first point
    theta = [*df[CRITERION], df[CRITERION].iloc[0]]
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
            hovertemplate=f"<b>{name}</b><br>%{{theta}}: %{{r}} points<extra></extra>",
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
        "subtitle": {
            "text": "Points for two school canteen menus, from 0 (poor) to 10 (good)",
            "font": {"size": 13, "color": INK_SOFT},
        },
    },
    polar={
        "bgcolor": PAGE_BG,
        "domain": {"x": [0.12, 0.88], "y": [0.1, 0.88]},
        "radialaxis": {
            "visible": True,
            "range": [0, ring_top],
            "tickvals": ring_values,
            "tickfont": {"size": 13, "color": INK_SOFT},
            "gridcolor": GRID,
            "showline": False,
            "angle": number_angle,
            "tickangle": 0,
            "side": "counterclockwise",
        },
        "angularaxis": {
            "rotation": 90,
            "direction": "clockwise",
            "tickfont": {"size": 16, "color": INK},
            "gridcolor": GRID,
            "linecolor": GRID,
        },
    },
    paper_bgcolor=PAGE_BG,
    font={"color": INK},
    hoverlabel={"font": {"size": 16}},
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
    margin={"l": 30, "r": 30, "t": 80, "b": 40},
)

# Square format: 2400 x 2400 px
fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
