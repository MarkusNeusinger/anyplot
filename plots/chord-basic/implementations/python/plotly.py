"""anyplot.ai
chord-basic: Basic Chord Diagram
Library: plotly 6.8.0 | Python 3.13.13
Quality: pending | Updated: 2026-06-17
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

# Imprint palette: one position per entity, in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
SOURCE = "Origin continent"  # role: source
TARGET = "Destination continent"  # role: target
VALUE = "Migrants (millions)"  # role: value

# Data: replace this block with your own edge list, for example df = pd.read_csv("flows.csv")
continents = ["Africa", "Asia", "Europe", "N. America", "S. America", "Oceania"]
flow_matrix = np.array(
    [
        [0, 5, 8, 3, 2, 1],
        [4, 0, 10, 7, 3, 5],
        [7, 12, 0, 8, 4, 3],
        [3, 6, 7, 0, 5, 2],
        [2, 3, 6, 7, 0, 1],
        [1, 4, 3, 2, 1, 0],
    ]
)
rows, cols = np.nonzero(flow_matrix)
df = pd.DataFrame(
    {SOURCE: [continents[r] for r in rows], TARGET: [continents[c] for c in cols], VALUE: flow_matrix[rows, cols]}
)

# Plot: reads only df and the constants above
df = df.dropna(subset=[SOURCE, TARGET, VALUE]).astype({SOURCE: object, TARGET: object, VALUE: float})
entities = list(pd.unique(pd.concat([df[SOURCE], df[TARGET]])))
n = len(entities)
color_of = {name: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, name in enumerate(entities)}
outgoing = df.groupby(SOURCE)[VALUE].sum().reindex(entities).fillna(0)
incoming = df.groupby(TARGET)[VALUE].sum().reindex(entities).fillna(0)
totals = outgoing + incoming

# Each arc spans a share of the circle equal to the entity's share of all flow ends
GAP = 0.02
unit = (1 - n * GAP) / totals.sum()  # circle fraction per unit of flow
arc_start = {}
position = 0.0
for name in entities:
    arc_start[name] = position
    position += totals[name] * unit + GAP


def to_angle(fraction):
    return 2 * np.pi * fraction - np.pi / 2


R_OUT, R_IN, R_LABEL = 1.0, 0.94, 1.17
fig = go.Figure()

# Entity arcs
for name in entities:
    start = arc_start[name]
    theta = to_angle(np.linspace(start, start + totals[name] * unit, 100))
    fig.add_trace(
        go.Scatter(
            x=np.concatenate([R_OUT * np.cos(theta), R_IN * np.cos(theta[::-1])]),
            y=np.concatenate([R_OUT * np.sin(theta), R_IN * np.sin(theta[::-1])]),
            fill="toself",
            fillcolor=color_of[name],
            line={"color": PAGE_BG, "width": 0.5},
            hovertemplate=(
                f"<b>{name}</b><br>Outgoing: {outgoing[name]:.0f}M<br>"
                f"Incoming: {incoming[name]:.0f}M<br>Total: {totals[name]:.0f}M<extra></extra>"
            ),
            showlegend=False,
        )
    )

# Chords: each flow takes a slot of its own width on the source arc and on the target arc
cursor = dict(arc_start)
t = np.linspace(0, 1, 40)
for source, target, flow in df.itertuples(index=False):
    width = flow * unit
    s0, s1 = cursor[source], cursor[source] + width
    cursor[source] = s1
    t0, t1 = cursor[target], cursor[target] + width
    cursor[target] = t1

    a_s = to_angle(np.linspace(s0, s1, 20))
    a_t = to_angle(np.linspace(t0, t1, 20))
    # Quadratic bezier through the center joins the end of one slot to the start of the next
    bez_a_x = (1 - t) ** 2 * R_IN * np.cos(a_s[-1]) + t**2 * R_IN * np.cos(a_t[0])
    bez_a_y = (1 - t) ** 2 * R_IN * np.sin(a_s[-1]) + t**2 * R_IN * np.sin(a_t[0])
    bez_b_x = (1 - t) ** 2 * R_IN * np.cos(a_t[-1]) + t**2 * R_IN * np.cos(a_s[0])
    bez_b_y = (1 - t) ** 2 * R_IN * np.sin(a_t[-1]) + t**2 * R_IN * np.sin(a_s[0])

    fig.add_trace(
        go.Scatter(
            x=np.concatenate([R_IN * np.cos(a_s), bez_a_x, R_IN * np.cos(a_t), bez_b_x]),
            y=np.concatenate([R_IN * np.sin(a_s), bez_a_y, R_IN * np.sin(a_t), bez_b_y]),
            fill="toself",
            fillcolor=color_of[source],
            opacity=0.5,
            line={"color": color_of[source], "width": 0.5},
            hovertemplate=f"<b>{source} → {target}</b><br>Flow: {flow:g}M<extra></extra>",
            hoveron="fills",
            showlegend=False,
        )
    )

# Entity labels at the perimeter, anchored away from the circle
for name in entities:
    mid = arc_start[name] + totals[name] * unit / 2
    angle = to_angle(mid)
    cos_a, sin_a = np.cos(angle), np.sin(angle)
    fig.add_annotation(
        x=R_LABEL * cos_a,
        y=R_LABEL * sin_a,
        text=f"<b>{name}</b><br><span style='font-size:12px;color:{INK_SOFT}'>{totals[name]:.0f}M</span>",
        font={"size": 15, "color": color_of[name]},
        showarrow=False,
        xanchor="left" if cos_a > 0.3 else "right" if cos_a < -0.3 else "center",
        yanchor="bottom" if sin_a > 0.3 else "top" if sin_a < -0.3 else "middle",
    )

# Style
title = "Migration Flows Between Continents · chord-basic · python · plotly · anyplot.ai"
title_fontsize = max(round(16 * 67 / len(title)) if len(title) > 67 else 16, 11)
LIMIT = R_LABEL * 1.3

fig.update_layout(
    autosize=False,
    title={
        "text": title,
        "font": {"size": title_fontsize, "color": INK},
        "x": 0.5,
        "xanchor": "center",
        "y": 0.98,
        "yanchor": "top",
    },
    xaxis={"visible": False, "range": [-LIMIT, LIMIT]},
    yaxis={"visible": False, "range": [-LIMIT, LIMIT], "scaleanchor": "x"},
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    showlegend=False,
    margin={"l": 20, "r": 20, "t": 50, "b": 20},
    hovermode="closest",
)

# Save: square canvas, 2400 x 2400
fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
