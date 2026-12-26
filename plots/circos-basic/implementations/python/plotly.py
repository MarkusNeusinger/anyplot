""" anyplot.ai
circos-basic: Circos Plot
Library: plotly 7.1.0 | Python 3.14.11
Quality: 86/100 | Updated: 2026-12-26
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

# Imprint palette: all eight positions, one per segment in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
GAP_DEG = 2  # gap between neighbouring segments on the outer ring
FULL_BAR = 100  # track value that fills a bar completely (percent)

# Columns: set these to your table's column names
SOURCE = "From ward"  # role: source
TARGET = "To ward"  # role: target
FLOW = "Patients moved in one month"  # role: value
TRACK = "Occupied beds"  # role: track_data

# Data: replace this block with your own edge list, for example df = pd.read_csv("moves.csv")
occupied = {
    "Emergency": 84,
    "Internal Medicine": 91,
    "Surgery": 77,
    "Intensive Care": 95,
    "Cardiology": 72,
    "Neurology": 66,
    "Geriatrics": 88,
    "Rehabilitation": 58,
}
moves = [
    ("Emergency", "Internal Medicine", 140),
    ("Internal Medicine", "Emergency", 24),
    ("Emergency", "Surgery", 95),
    ("Surgery", "Emergency", 11),
    ("Emergency", "Intensive Care", 48),
    ("Intensive Care", "Emergency", 16),
    ("Emergency", "Cardiology", 56),
    ("Cardiology", "Emergency", 8),
    ("Internal Medicine", "Intensive Care", 34),
    ("Intensive Care", "Internal Medicine", 27),
    ("Internal Medicine", "Geriatrics", 62),
    ("Geriatrics", "Internal Medicine", 41),
    ("Surgery", "Intensive Care", 70),
    ("Intensive Care", "Surgery", 14),
    ("Neurology", "Rehabilitation", 38),
    ("Rehabilitation", "Neurology", 6),
    ("Geriatrics", "Rehabilitation", 52),
    ("Rehabilitation", "Geriatrics", 12),
    ("Cardiology", "Intensive Care", 20),
    ("Intensive Care", "Cardiology", 9),
    ("Emergency", "Neurology", 36),
    ("Internal Medicine", "Cardiology", 29),
    ("Internal Medicine", "Neurology", 18),
    ("Surgery", "Rehabilitation", 44),
    ("Surgery", "Geriatrics", 13),
    ("Intensive Care", "Neurology", 22),
    ("Intensive Care", "Rehabilitation", 31),
    ("Cardiology", "Rehabilitation", 26),
    ("Neurology", "Geriatrics", 15),
]
df = pd.DataFrame([{SOURCE: s, TARGET: t, FLOW: v, TRACK: occupied[s]} for s, t, v in moves])

# Plot: reads only df and the constants above
names = list(pd.unique(pd.concat([df[SOURCE], df[TARGET]], ignore_index=True)))
n_segments = len(names)
position = {name: k for k, name in enumerate(names)}
src_idx = df[SOURCE].map(position).to_numpy()
tgt_idx = df[TARGET].map(position).to_numpy()
values = df[FLOW].to_numpy(dtype=float)
# Track value per segment: from the rows where the segment is the source, else the median
track = df.drop_duplicates(SOURCE).set_index(SOURCE)[TRACK].reindex(names)
track = track.fillna(track.median()).to_numpy(dtype=float)
flow_of = {(s, t): v for s, t, v in zip(df[SOURCE], df[TARGET], df[FLOW], strict=True)}

# Every ribbon end is as wide as its value, on one scale: degrees per unit of flow
deg_per_unit = (360 - GAP_DEG * n_segments) / (2 * values.sum())

# Ends on each segment, ordered by the clockwise distance to the partner so ribbons do not cross needlessly;
# for one pair both ways the outgoing end comes first on both segments, which nests the two ribbons
ends = [[] for _ in range(n_segments)]
for r in range(len(df)):
    s, t = src_idx[r], tgt_idx[r]
    ends[s].append(((t - s) % n_segments, 0, r))
    ends[t].append(((s - t) % n_segments, 1, r))

# Arc of each segment = its ribbon ends side by side
spans = {}
start_angles = np.zeros(n_segments)
segment_angles = np.zeros(n_segments)
cursor = 0.0
for i in range(n_segments):
    start_angles[i] = cursor
    angle = start_angles[i]
    for _, role, r in sorted(ends[i], key=lambda e: (-e[0], e[1])):
        spans[(r, role)] = (angle, angle + values[r] * deg_per_unit)
        angle += values[r] * deg_per_unit
    segment_angles[i] = angle - start_angles[i]
    cursor = angle + GAP_DEG

# Radii of the layers: ribbons inside, the track around them, the ring outside
outer_r = 1.0
ring_r = 0.90
track_r_outer = 0.86
track_r_inner = 0.70
ribbon_r = 0.66

fig = go.Figure()

# Outer ring segments with labels
for i, name in enumerate(names):
    mid_deg = start_angles[i] + segment_angles[i] / 2
    theta = np.radians(np.linspace(start_angles[i], start_angles[i] + segment_angles[i], 60))
    x_arc = np.concatenate([outer_r * np.cos(theta), ring_r * np.cos(theta[::-1])])
    y_arc = np.concatenate([outer_r * np.sin(theta), ring_r * np.sin(theta[::-1])])
    fig.add_trace(
        go.Scatter(
            x=np.append(x_arc, x_arc[0]),
            y=np.append(y_arc, y_arc[0]),
            fill="toself",
            fillcolor=IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)],
            line={"color": PAGE_BG, "width": 0.8},
            mode="lines",
            hoveron="fills",
            hoverinfo="text",
            text=name,
            name=name,
            showlegend=False,
        )
    )

    if 45 < mid_deg < 135:
        xanchor, yanchor = "center", "bottom"
    elif 225 < mid_deg < 315:
        side = np.cos(np.radians(mid_deg))
        xanchor, yanchor = ("left" if side > 0.4 else "right" if side < -0.4 else "center"), "top"
    elif mid_deg <= 45 or mid_deg >= 315:
        xanchor, yanchor = "left", "middle"
    else:
        xanchor, yanchor = "right", "middle"
    fig.add_annotation(
        x=(outer_r + 0.04) * np.cos(np.radians(mid_deg)),
        y=(outer_r + 0.04) * np.sin(np.radians(mid_deg)),
        text=name.replace(" ", "<br>") if len(name) > 12 else name,
        showarrow=False,
        font={"size": 11, "color": INK},
        xanchor=xanchor,
        yanchor=yanchor,
    )

# Inner track: a full-scale backdrop per segment and a bar from zero for its value
for i, name in enumerate(names):
    theta = np.radians(np.linspace(start_angles[i], start_angles[i] + segment_angles[i], 40))
    bar_r = track_r_inner + (track_r_outer - track_r_inner) * track[i] / FULL_BAR
    for radius_out, fillcolor, line_color, opacity, hover in (
        (track_r_outer, ELEVATED_BG, INK_SOFT, 1.0, "skip"),
        (bar_r, IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)], PAGE_BG, 1.0, "text"),
    ):
        x_bar = np.concatenate([radius_out * np.cos(theta), track_r_inner * np.cos(theta[::-1])])
        y_bar = np.concatenate([radius_out * np.sin(theta), track_r_inner * np.sin(theta[::-1])])
        fig.add_trace(
            go.Scatter(
                x=np.append(x_bar, x_bar[0]),
                y=np.append(y_bar, y_bar[0]),
                fill="toself",
                fillcolor=fillcolor,
                opacity=opacity,
                mode="lines",
                line={"color": line_color, "width": 0.4},
                hoveron="fills",
                hoverinfo=hover,
                text=f"{name}: {track[i]:g}% of beds occupied",
                showlegend=False,
            )
        )

# Ribbons: one per row, as wide at both ends as the value, in the color of the source segment
t = np.linspace(0, 1, 30)
for r in np.argsort(-values):
    a0, a1 = spans[(r, 0)]
    b0, b1 = spans[(r, 1)]
    src_name, tgt_name = df[SOURCE].iloc[r], df[TARGET].iloc[r]
    ang_a = np.radians(np.linspace(a0, a1, 12))
    ang_b = np.radians(np.linspace(b0, b1, 12))
    xa, ya = ribbon_r * np.cos(ang_a), ribbon_r * np.sin(ang_a)
    xb, yb = ribbon_r * np.cos(ang_b), ribbon_r * np.sin(ang_b)
    # Quadratic curves with the control point at the centre join the end of one arc to the start of the next
    x_ribbon = np.concatenate([xa, (1 - t) ** 2 * xa[-1] + t**2 * xb[0], xb, (1 - t) ** 2 * xb[-1] + t**2 * xa[0]])
    y_ribbon = np.concatenate([ya, (1 - t) ** 2 * ya[-1] + t**2 * yb[0], yb, (1 - t) ** 2 * yb[-1] + t**2 * ya[0]])

    hover = f"{src_name} → {tgt_name}: {values[r]:g} patients"
    if (tgt_name, src_name) in flow_of:
        hover += f"<br>{tgt_name} → {src_name}: {flow_of[(tgt_name, src_name)]:g} patients"
    fig.add_trace(
        go.Scatter(
            x=np.append(x_ribbon, x_ribbon[0]),
            y=np.append(y_ribbon, y_ribbon[0]),
            fill="toself",
            fillcolor=IMPRINT_PALETTE[src_idx[r] % len(IMPRINT_PALETTE)],
            opacity=0.6,
            mode="lines",
            line={"color": PAGE_BG, "width": 0.4},
            hoveron="fills",
            hoverinfo="text",
            text=hover,
            showlegend=False,
        )
    )

# Caption explaining the layers
fig.add_annotation(
    xref="paper",
    yref="paper",
    x=0.5,
    y=0.0,
    yanchor="top",
    showarrow=False,
    text=(
        f"Ribbon width: {FLOW.lower()}, in the color of the ward they leave<br>"
        f"Inner bar: {TRACK.lower()}, full bar = {FULL_BAR}%"
    ),
    font={"size": 10, "color": INK_SOFT},
    align="center",
)

# Style
fig.update_layout(
    autosize=False,
    width=600,
    height=600,
    title={"text": "circos-basic · python · plotly · anyplot.ai", "font": {"size": 16, "color": INK}, "x": 0.5},
    showlegend=False,
    xaxis={"visible": False, "range": [-1.36, 1.36], "scaleanchor": "y", "scaleratio": 1},
    yaxis={"visible": False, "range": [-1.2, 1.17]},
    plot_bgcolor=PAGE_BG,
    paper_bgcolor=PAGE_BG,
    margin={"l": 10, "r": 10, "t": 40, "b": 52},
)

fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
