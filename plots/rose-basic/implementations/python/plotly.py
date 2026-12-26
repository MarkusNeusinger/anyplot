"""anyplot.ai
rose-basic: Basic Rose Chart
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.25)" if THEME == "light" else "rgba(240,239,232,0.25)"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp (marks): coloured bars on the page, single-polarity continuous data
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
        HOUR: [f"{h}\u2013{h + 1}" for h in range(24)],
        ACCIDENTS: [
            330,
            240,
            180,
            130,
            100,
            150,
            420,
            1000,
            1030,
            900,
            640,
            690,
            900,
            880,
            900,
            1000,
            1150,
            1290,
            1369,
            1120,
            880,
            700,
            560,
            420,
        ],
    }
)

# Plot: reads only df and the constants above
n = len(df)
top = df[ACCIDENTS].max()
ring_step = 0.5 * 10 ** np.floor(np.log10(top))
r_max = top * 1.14
ring_values = [float(v) for v in np.arange(ring_step, r_max, ring_step)]

# Plot geometry in pixels of the 600 x 600 figure: the polar disc is the largest circle in the margins
W = H = 600
M_L, M_R, M_T, M_B = 60, 60, 50, 60
radius_px = min(W - M_L - M_R, H - M_T - M_B) / 2
cx, cy = M_L + (W - M_L - M_R) / 2, M_T + (H - M_T - M_B) / 2

fig = go.Figure()
fig.add_trace(
    go.Barpolar(
        r=df[ACCIDENTS],
        theta=df[HOUR],
        width=1,
        marker={
            "color": df[ACCIDENTS],
            "colorscale": SEQ_MARKS,
            "cmin": 0,
            "cmax": top,
            "line": {"color": PAGE_BG, "width": 1},
        },
        hovertemplate="<b>%{theta} h</b><br>%{r:,} road accidents<extra></extra>",
    )
)

# Ring labels: upright, on the boundary between the 4-5 and 5-6 wedges (22.5 degrees counter-clockwise from east)
label_angle = np.radians(90 - 15 * 4.5)
for v in ring_values:
    d = radius_px * v / r_max
    fig.add_annotation(
        x=(cx + d * np.cos(label_angle)) / W,
        y=1 - (cy - d * np.sin(label_angle)) / H,
        xref="paper",
        yref="paper",
        text=f"{v:,.0f}",
        showarrow=False,
        font={"size": 14, "color": INK_SOFT},
        bgcolor=PAGE_BG,
        borderpad=1,
    )

# Style
title = "Road Accidents in One Year by Hour · rose-basic · python · plotly · anyplot.ai"
fig.update_layout(
    autosize=False,
    width=W,
    height=H,
    title={"text": title, "font": {"size": 16, "color": INK}, "x": 0.5, "xanchor": "center"},
    paper_bgcolor=PAGE_BG,
    font={"color": INK},
    polar={
        "bgcolor": PAGE_BG,
        "hole": 0,
        "angularaxis": {
            "type": "category",
            "categoryarray": list(df[HOUR]),
            "tickfont": {"size": 15, "color": INK_SOFT},
            "direction": "clockwise",
            "rotation": 90,
            "showgrid": False,
            "showline": False,
            "ticks": "",
        },
        "radialaxis": {
            "range": [0, r_max],
            "tickmode": "array",
            "tickvals": ring_values,
            "showticklabels": False,
            "showline": False,
            "ticks": "",
            "gridcolor": GRID,
            "gridwidth": 1,
        },
    },
    showlegend=False,
    margin={"l": M_L, "r": M_R, "t": M_T, "b": M_B},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=W, height=H, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
