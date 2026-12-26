"""anyplot.ai
rose-basic: Basic Rose Chart
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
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

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp (marks): coloured wedges on the page, single-polarity continuous data
SEQ_MARKS = (
    [[0.0, "#009E73"], [0.687, "#024582"], [1.0, "#351E45"]]
    if THEME == "light"
    else [[0.0, "#6F7E20"], [0.21, "#009E73"], [1.0, "#CDD9FF"]]
)

# Columns: set these to your table's column names
HOUR = "Hour of the day"  # role: category
ACCIDENTS = "Road accidents"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("accidents.csv")
df = pd.DataFrame(
    {
        HOUR: [f"{h}–{h + 1}" for h in range(24)],
        ACCIDENTS: [
            380,
            240,
            150,
            120,
            100,
            170,
            380,
            790,
            1030,
            900,
            780,
            780,
            850,
            830,
            850,
            1000,
            1130,
            1290,
            1369,
            1100,
            900,
            760,
            620,
            480,
        ],
    }
)

# Plot: reads only df and the constants above
n = len(df)
step = 360 / n
angles = [step * i for i in range(n)]
top = df[ACCIDENTS].max()
ring_values = [500, 1000, 1500]
ring_angle = step * 4.5  # on the line between the hours 4–5 and 5–6

fig = go.Figure()
fig.add_trace(
    go.Barpolar(
        r=df[ACCIDENTS],
        theta=angles,
        width=step,
        customdata=df[HOUR],
        marker={
            "color": df[ACCIDENTS],
            "colorscale": SEQ_MARKS,
            "cmin": 0,
            "cmax": top,
            "line": {"color": PAGE_BG, "width": 1},
        },
        hovertemplate="<b>%{customdata} h</b><br>%{r:,} road accidents<extra></extra>",
    )
)
fig.add_trace(
    go.Scatterpolar(
        r=ring_values,
        theta=[ring_angle] * len(ring_values),
        mode="text",
        text=[f"{v:,}" for v in ring_values],
        textfont={"size": 13, "color": INK_SOFT},
        textposition="middle center",
        hoverinfo="skip",
    )
)

# Style
title = "Road Accidents in One Year by Hour · rose-basic · python · plotly · anyplot.ai"
fig.update_layout(
    autosize=False,
    width=600,
    height=600,
    title={"text": title, "font": {"size": 12, "color": INK}, "x": 0.5, "xanchor": "center"},
    paper_bgcolor=PAGE_BG,
    font={"color": INK},
    polar={
        "bgcolor": PAGE_BG,
        "hole": 0,
        "angularaxis": {
            "type": "linear",
            "thetaunit": "degrees",
            "direction": "clockwise",
            "rotation": 90,
            "tickmode": "array",
            "tickvals": angles,
            "ticktext": df[HOUR].tolist(),
            "tickfont": {"size": 12, "color": INK_SOFT},
            "showgrid": False,
            "showline": False,
        },
        "radialaxis": {
            "range": [0, ring_values[-1] * 1.04],
            "tickmode": "array",
            "tickvals": ring_values,
            "showticklabels": False,
            "ticks": "",
            "showline": False,
            "gridcolor": GRID,
            "gridwidth": 1,
        },
    },
    showlegend=False,
    margin={"l": 40, "r": 40, "t": 50, "b": 40},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
