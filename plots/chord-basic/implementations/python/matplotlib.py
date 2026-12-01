""" anyplot.ai
chord-basic: Basic Chord Diagram
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 85/100 | Created: 2026-12-01
"""

import os

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.path import Path


# Theme-adaptive chrome (Imprint palette): only chrome flips between themes,
# the categorical data colors stay constant.
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"

# Imprint categorical palette: first series is always brand green (#009E73)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
SOURCE = "Origin"  # role: source
TARGET = "Destination"  # role: target
VALUE = "Migrants (millions)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("flows.csv")
# Migration flows between continents, one row per directed flow
names = ["Africa", "Asia", "Europe", "N. America", "S. America", "Oceania"]
flow_matrix = [
    [0, 12, 8, 5, 2, 1],  # From Africa
    [8, 0, 15, 10, 3, 4],  # From Asia
    [3, 10, 0, 8, 4, 2],  # From Europe
    [2, 6, 12, 0, 7, 3],  # From N. America
    [1, 2, 5, 8, 0, 1],  # From S. America
    [0, 3, 2, 2, 1, 0],  # From Oceania
]
df = pd.DataFrame(
    [
        {SOURCE: names[i], TARGET: names[j], VALUE: flow}
        for i, row in enumerate(flow_matrix)
        for j, flow in enumerate(row)
        if flow > 0
    ]
)

# Plot: reads only df and the constants above
entities = list(pd.unique(df[[SOURCE, TARGET]].to_numpy().ravel()))
n = len(entities)
colors = [IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i in range(n)]
index = {name: i for i, name in enumerate(entities)}
flows = df.assign(src=df[SOURCE].map(index), tgt=df[TARGET].map(index))

# Calculate entity totals and arc geometry
totals = np.array(
    [flows.loc[flows.src == i, VALUE].sum() + flows.loc[flows.tgt == i, VALUE].sum() for i in range(n)], dtype=float
)
total_flow = totals.sum()
gap_deg = 3
available_deg = 360 - gap_deg * n
arc_spans = (totals / total_flow) * available_deg

# Start angles (clockwise from top)
start_angles = np.zeros(n)
angle = 90
for i in range(n):
    start_angles[i] = angle
    angle -= arc_spans[i] + gap_deg

# Plot — square canvas (2400x2400) for the circular chart
fig, ax = plt.subplots(figsize=(6, 6), dpi=400, subplot_kw={"aspect": "equal"})
fig.set_facecolor(PAGE_BG)
ax.set_xlim(-1.6, 1.6)
ax.set_ylim(-1.6, 1.6)
ax.set_facecolor(PAGE_BG)
ax.axis("off")

radius = 1.0
arc_width = 0.09
inner_r = radius - arc_width

# Draw outer arcs — separators use the page bg so segments read cleanly on both themes
for i in range(n):
    theta1 = start_angles[i] - arc_spans[i]
    theta2 = start_angles[i]
    wedge = mpatches.Wedge(
        (0, 0), radius, theta1, theta2, width=arc_width, facecolor=colors[i], edgecolor=PAGE_BG, linewidth=2
    )
    ax.add_patch(wedge)

    # Label placement — color-coordinated with the entity arc
    mid = np.radians((theta1 + theta2) / 2)
    lx, ly = (radius + 0.13) * np.cos(mid), (radius + 0.13) * np.sin(mid)
    mid_deg = np.degrees(mid) % 360
    ha = (
        "center"
        if mid_deg < 15 or mid_deg > 345 or 165 < mid_deg < 195
        else ("right" if 90 < mid_deg < 270 else "left")
    )
    ax.text(lx, ly, entities[i], fontsize=12, fontweight="bold", ha=ha, va="center", color=colors[i])

# Track angular position within each arc for chord placement
unit_angles = arc_spans / totals

# Pre-compute chord positions to avoid cursor interference from draw order
min_chord_deg = 1.5  # minimum angular span for visibility
chord_params = []
pos_cursors = start_angles.copy()
for i in range(n):
    for j in range(n):
        for flow in flows.loc[(flows.src == i) & (flows.tgt == j), VALUE]:
            src_span = max(flow * unit_angles[i], min_chord_deg)
            src_end = pos_cursors[i]
            src_start = src_end - src_span
            pos_cursors[i] = src_start

            tgt_span = max(flow * unit_angles[j], min_chord_deg)
            tgt_end = pos_cursors[j]
            tgt_start = tgt_end - tgt_span
            pos_cursors[j] = tgt_start

            chord_params.append(
                {
                    "i": i,
                    "j": j,
                    "src_start": src_start,
                    "src_end": src_end,
                    "tgt_start": tgt_start,
                    "tgt_end": tgt_end,
                    "color": colors[i],
                    "flow": flow,
                }
            )

# Sort by flow magnitude so largest chords render on top
chord_params.sort(key=lambda c: c["flow"])

# Draw chords using cubic Bezier paths
n_arc_pts = 30
ctrl_factor = 0.25
flow_max = df[VALUE].max()

for c in chord_params:
    s1, e1 = np.radians(c["src_start"]), np.radians(c["src_end"])
    s2, e2 = np.radians(c["tgt_start"]), np.radians(c["tgt_end"])

    arc1_t = np.linspace(s1, e1, n_arc_pts)
    arc1 = np.column_stack([inner_r * np.cos(arc1_t), inner_r * np.sin(arc1_t)])

    arc2_t = np.linspace(s2, e2, n_arc_pts)
    arc2 = np.column_stack([inner_r * np.cos(arc2_t), inner_r * np.sin(arc2_t)])

    # Build closed path: arc1 -> bezier -> arc2 -> bezier -> close
    verts = [arc1[0]]
    codes = [Path.MOVETO]

    for pt in arc1[1:]:
        verts.append(pt)
        codes.append(Path.LINETO)

    verts.extend([arc1[-1] * ctrl_factor, arc2[0] * ctrl_factor, arc2[0]])
    codes.extend([Path.CURVE4, Path.CURVE4, Path.CURVE4])

    for pt in arc2[1:]:
        verts.append(pt)
        codes.append(Path.LINETO)

    verts.extend([arc2[-1] * ctrl_factor, arc1[0] * ctrl_factor, arc1[0]])
    codes.extend([Path.CURVE4, Path.CURVE4, Path.CURVE4])

    # Scale alpha and linewidth by flow magnitude for clear visual hierarchy.
    # Floor raised so the smallest flows (e.g. Oceania links) stay legible.
    flow_ratio = c["flow"] / flow_max
    alpha = 0.35 + 0.5 * flow_ratio**0.6
    lw = 0.4 + 1.3 * flow_ratio
    patch = mpatches.PathPatch(
        Path(verts, codes), facecolor=c["color"], edgecolor=c["color"], linewidth=lw, alpha=alpha
    )
    ax.add_patch(patch)

# Title: fontsize scales with length to avoid overflow
title = "Continental Migration · chord-basic · python · matplotlib · anyplot.ai"
title_fs = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12
ax.set_title(title, fontsize=title_fs, fontweight="medium", pad=10, color=INK)

fig.subplots_adjust(left=0.04, right=0.96, top=0.92, bottom=0.04)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
