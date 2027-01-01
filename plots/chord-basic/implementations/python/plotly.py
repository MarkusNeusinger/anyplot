"""anyplot.ai
chord-basic: Basic Chord Diagram
Library: plotly 7.1.0 | Python 3.14.11
Quality: pending | Updated: 2027-01-01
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

# Imprint palette: all eight positions, one per entity in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
SOURCE = "Origin"  # role: source
TARGET = "Destination"  # role: target
VALUE = "Flow (million riders)"  # role: value

# Data: replace this block with your own edge list, for example df = pd.read_csv("flows.csv")
names = ["Airport", "Downtown", "University", "Lakeside", "Stadium", "Suburbs"]
matrix = [
    [0, 5, 8, 3, 2, 1],
    [4, 0, 10, 7, 3, 5],
    [7, 12, 0, 8, 4, 3],
    [3, 6, 7, 0, 5, 2],
    [2, 3, 6, 7, 0, 1],
    [1, 4, 3, 2, 1, 0],
]
df = pd.DataFrame(
    [(names[i], names[j], matrix[i][j]) for i in range(len(names)) for j in range(len(names)) if matrix[i][j] > 0],
    columns=[SOURCE, TARGET, VALUE],
)

# Plot: reads only df and the constants above
entities = list(dict.fromkeys(pd.concat([df[SOURCE], df[TARGET]])))
n = len(entities)
outgoing = df.groupby(SOURCE)[VALUE].sum().reindex(entities).fillna(0)
incoming = df.groupby(TARGET)[VALUE].sum().reindex(entities).fillna(0)
totals = outgoing + incoming

# Arc layout as fractions of the circle: arcs tile the circle once, chord slots equal their flows
gap = 0.02
unit = (1 - n * gap) / totals.sum()
arc_start = {}
pos = gap / 2
for name in entities:
    arc_start[name] = pos
    pos += totals[name] * unit + gap
cursor = dict(arc_start)
color = {name: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, name in enumerate(entities)}

R_IN = 0.94
turn = 2 * np.pi


def point(frac, radius=1.0):
    angle = turn * frac - np.pi / 2
    return radius * np.cos(angle), radius * np.sin(angle)


fig = go.Figure()

# Arcs
for name in entities:
    frac = np.linspace(arc_start[name], arc_start[name] + totals[name] * unit, 80)
    ox, oy = point(frac)
    ix, iy = point(frac[::-1], R_IN)
    fig.add_trace(
        go.Scatter(
            x=np.concatenate([ox, ix]),
            y=np.concatenate([oy, iy]),
            fill="toself",
            fillcolor=color[name],
            line={"color": PAGE_BG, "width": 0.5},
            text=(
                f"<b>{name}</b><br>Outgoing: {outgoing[name]:g}M<br>Incoming: {incoming[name]:g}M"
                f"<br>Total: {totals[name]:g}M"
            ),
            hoveron="fills",
            hoverinfo="text",
            name=name,
            legendgroup=name,
        )
    )

# Chords: each flow takes a slot of width flow * unit on its source arc and on its target arc
t = np.linspace(0, 1, 40)
for src, tgt, flow in zip(df[SOURCE], df[TARGET], df[VALUE], strict=True):
    width = flow * unit
    s0, s1 = cursor[src], cursor[src] + width
    cursor[src] = s1
    t0, t1 = cursor[tgt], cursor[tgt] + width
    cursor[tgt] = t1

    s_arc = point(np.linspace(s0, s1, 20), R_IN)
    t_arc = point(np.linspace(t0, t1, 20), R_IN)
    # Quadratic Bezier curves through the centre join the slot ends
    c1 = (1 - t) ** 2, t**2
    link1 = (c1[0] * s_arc[0][-1] + c1[1] * t_arc[0][0], c1[0] * s_arc[1][-1] + c1[1] * t_arc[1][0])
    link2 = (c1[0] * t_arc[0][-1] + c1[1] * s_arc[0][0], c1[0] * t_arc[1][-1] + c1[1] * s_arc[1][0])

    fig.add_trace(
        go.Scatter(
            x=np.concatenate([s_arc[0], link1[0], t_arc[0], link2[0]]),
            y=np.concatenate([s_arc[1], link1[1], t_arc[1], link2[1]]),
            fill="toself",
            fillcolor=color[src],
            opacity=0.5,
            line={"color": color[src], "width": 0.3},
            text=(
                f"<b>{src} → {tgt}</b><br>Flow: {flow:g}M riders<br>Share: {flow / df[VALUE].sum() * 100:.1f}% of total"
            ),
            hoveron="fills",
            hoverinfo="text",
            showlegend=False,
        )
    )

# Entity labels beside each arc
for name in entities:
    mid = arc_start[name] + totals[name] * unit / 2
    lx, ly = point(mid, 1.05)
    angle_deg = (np.degrees(turn * mid - np.pi / 2)) % 360
    if 60 < angle_deg < 120:
        xanchor, yanchor = "center", "bottom"
    elif 240 < angle_deg < 300:
        xanchor, yanchor = "center", "top"
    elif 120 <= angle_deg <= 240:
        xanchor, yanchor = "right", "middle"
    else:
        xanchor, yanchor = "left", "middle"
    fig.add_annotation(
        x=lx,
        y=ly,
        text=f"<b>{name}</b> {totals[name]:g}M",
        font={"size": 14, "color": INK},
        showarrow=False,
        xanchor=xanchor,
        yanchor=yanchor,
    )

# Style
title = "Metro Rides Between City Zones · chord-basic · python · plotly · anyplot.ai"
title_fontsize = max(round(16 * 67 / len(title)) if len(title) > 67 else 16, 11)

fig.update_layout(
    autosize=False,
    title={
        "text": title,
        "font": {"size": title_fontsize, "color": INK},
        "x": 0.5,
        "xanchor": "center",
        "y": 0.985,
        "yanchor": "top",
    },
    xaxis={"visible": False, "range": [-1.52, 1.52]},
    yaxis={"visible": False, "range": [-1.52, 1.52], "scaleanchor": "x"},
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    showlegend=False,
    margin={"l": 10, "r": 10, "t": 40, "b": 10},
    hovermode="closest",
    hoverlabel={"bgcolor": ELEVATED_BG, "bordercolor": INK_SOFT, "font": {"size": 13, "color": INK}},
)

# Save: square canvas, 2400 x 2400
fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
