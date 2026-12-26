"""anyplot.ai
circos-basic: Circos Plot
Library: seaborn 0.13.2 | Python 3.14.11
Quality: pending | Updated: 2026-12-26
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import to_rgba
from matplotlib.patches import PathPatch
from matplotlib.path import Path


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: one position per segment, in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

sns.set_theme(
    style="white",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.edgecolor": INK_SOFT,
        "axes.labelcolor": INK,
        "text.color": INK,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Constants
GAP_DEG = 3.0  # empty angle between neighbouring segments

# Columns: set these to your table's column names
RINGED_AT = "Ringed at"  # role: source
FOUND_AT = "Found again at"  # role: target
BIRDS = "Birds per year"  # role: value
SPECIES = "Species at ringing site"  # role: track_data

# Data: replace this block with your own edge list, for example df = pd.read_csv("recoveries.csv")
sites = ["Reedmere", "Saltholm", "Heron Fen", "Alder Carr", "Stillwater", "Marl Pools", "Tern Flats", "Kestrel"]
species_counted = dict(zip(sites, [142, 188, 96, 74, 165, 118, 131, 83], strict=True))
# 16 pairs of wetlands, each with the birds found again in both directions
pair_index = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 7), (7, 0)]
pair_index += [(0, 3), (0, 4), (1, 5), (1, 6), (2, 5), (2, 7), (3, 6), (4, 7)]
there = [34, 22, 48, 15, 41, 27, 19, 52, 12, 31, 44, 9, 26, 38, 17, 23]
back = [28, 17, 36, 21, 33, 45, 14, 40, 8, 25, 58, 13, 30, 19, 24, 35]
flows = [(sites[a], sites[b], n) for (a, b), n in zip(pair_index, there, strict=True)]
flows += [(sites[b], sites[a], n) for (a, b), n in zip(pair_index, back, strict=True)]
df = pd.DataFrame(flows, columns=[RINGED_AT, FOUND_AT, BIRDS])
df[SPECIES] = df[RINGED_AT].map(species_counted)

# Plot: reads only df and the constants above
df = df.dropna(subset=[RINGED_AT, FOUND_AT, BIRDS])  # a flow without a count draws no ribbon
outflow = df.groupby(RINGED_AT, sort=False)[BIRDS].sum()
inflow = df.groupby(FOUND_AT, sort=False)[BIRDS].sum()
cities = list(dict.fromkeys(pd.concat([df[RINGED_AT], df[FOUND_AT]])))
n_cities = len(cities)
total_flow = pd.Series({c: outflow.get(c, 0) + inflow.get(c, 0) for c in cities})
species = df.groupby(RINGED_AT, sort=False)[SPECIES].mean().reindex(cities)  # NaN where a site has no count
track_full = 50 * np.ceil(species.max() / 50) if species.notna().any() else 1.0  # value of a full bar
color_of = {c: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, c in enumerate(cities)}

# Segment angles (degrees, clockwise from 90°): arc length follows each site's total flow
usable = 360.0 - GAP_DEG * n_cities
spans = total_flow / total_flow.sum() * usable
seg_start = {}
cursor = 90.0
for c in cities:
    seg_start[c] = cursor
    cursor -= spans[c] + GAP_DEG

# Ribbon slots: every flow gets an arc inside its segment whose length is proportional to the flow
used = dict.fromkeys(cities, 0.0)
slots = []
for origin, dest, value in zip(df[RINGED_AT], df[FOUND_AT], df[BIRDS], strict=True):
    arcs = []
    for c in (origin, dest):
        width = value / total_flow[c] * spans[c]
        a0 = seg_start[c] - used[c]
        used[c] += width
        arcs.append((a0, a0 - width))
    slots.append((origin, arcs[0], arcs[1]))

R_OUT, R_RING_IN = 1.0, 0.89
R_TRACK_OUT, R_TRACK_IN = 0.85, 0.68
R_RIBBON = 0.64

# The circle spans two thirds of the canvas width: radius 1 on an x range of 3
fig = plt.figure(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax = fig.add_axes((0, 0, 1, 1))
ax.set_aspect("equal")
ax.set_xlim(-1.5, 1.5)
ax.set_ylim(-1.5, 1.5)
ax.axis("off")

# Ribbons first, so the rings sit on top; a thin page-colored line separates neighbours
for origin, slot_a, slot_b in slots:
    ends = []
    for a0, a1 in (slot_a, slot_b):
        theta = np.radians(np.linspace(a0, a1, 12))
        ends.append(np.column_stack([R_RIBBON * np.cos(theta), R_RIBBON * np.sin(theta)]))
    centre = (0.0, 0.0)  # quadratic bezier control point between the two arcs
    verts = [*ends[0], centre, ends[1][0], *ends[1][1:], centre, ends[0][0]]
    codes = [Path.MOVETO] + [Path.LINETO] * 11 + [Path.CURVE3] * 2 + [Path.LINETO] * 11 + [Path.CURVE3] * 2
    ax.add_patch(
        PathPatch(
            Path(verts, codes), facecolor=to_rgba(color_of[origin], 0.5), edgecolor=PAGE_BG, linewidth=0.4, zorder=1
        )
    )

for c in cities:
    a0 = seg_start[c]
    a1 = a0 - spans[c]
    theta = np.radians(np.linspace(a0, a1, 60))
    cos_t, sin_t = np.cos(theta), np.sin(theta)

    # Outer ring: one segment per site. Inner track: faint full-span band, kept empty for a site
    # without a count, and a bar whose height is the species counted
    layers = [(R_RING_IN, R_OUT, color_of[c], 0.95, 3), (R_TRACK_IN, R_TRACK_OUT, INK_SOFT, 0.12, 2)]
    if pd.notna(species[c]):
        bar_top = R_TRACK_IN + (R_TRACK_OUT - R_TRACK_IN) * min(species[c] / track_full, 1.0)
        layers.append((R_TRACK_IN, bar_top, color_of[c], 0.85, 3))
    for r_in, r_out, color, alpha, zorder in layers:
        ax.fill(
            np.concatenate([r_out * cos_t, r_in * cos_t[::-1]]),
            np.concatenate([r_out * sin_t, r_in * sin_t[::-1]]),
            color=color,
            alpha=alpha,
            linewidth=0,
            zorder=zorder,
        )

    # Segment name level beside its arc, never rotated
    mid = np.radians((a0 + a1) / 2)
    side = np.cos(mid)
    ax.text(
        1.04 * np.cos(mid),
        1.04 * np.sin(mid),
        c,
        ha="left" if side > 0.25 else "right" if side < -0.25 else "center",
        va="center" if abs(side) > 0.25 else "bottom" if np.sin(mid) > 0 else "top",
        fontsize=10,
        fontweight="bold",
        color=INK,
    )

fig.suptitle("circos-basic · python · seaborn · anyplot.ai", fontsize=13, fontweight="bold", color=INK, y=0.96)

# Caption in place of a legend
fig.text(
    0.5,
    0.085,
    "Ribbon width: ringed birds found again in a year, in the color of the wetland of ringing",
    ha="center",
    va="center",
    fontsize=8,
    color=INK_SOFT,
)
fig.text(
    0.5,
    0.05,
    f"Inner bars: bird species counted at the wetland, full bar = {track_full:g}",
    ha="center",
    va="center",
    fontsize=8,
    color=INK_SOFT,
)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
