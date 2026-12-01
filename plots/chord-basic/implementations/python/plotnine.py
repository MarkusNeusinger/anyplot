"""anyplot.ai
chord-basic: Basic Chord Diagram
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    coord_fixed,
    element_rect,
    element_text,
    geom_polygon,
    geom_text,
    ggplot,
    labs,
    scale_fill_manual,
    theme,
    theme_void,
)


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"

# Imprint palette — canonical order, first series #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
SOURCE = "Origin"  # role: source
TARGET = "Destination"  # role: target
VALUE = "Flow (thousand people / year)"  # role: value

# Data: annual migration flows between 6 continents; replace with your own edge list,
# for example df = pd.read_csv("flows.csv")
names = ["Africa", "Asia", "Europe", "N. America", "S. America", "Oceania"]
# flows[i][j] = flow FROM names[i] TO names[j] (diagonal = 0, no self-flow)
flows = [
    [0, 35, 90, 40, 5, 8],
    [20, 0, 110, 130, 10, 45],
    [25, 30, 0, 70, 15, 30],
    [10, 35, 40, 0, 25, 12],
    [4, 8, 55, 60, 0, 5],
    [3, 25, 20, 15, 2, 0],
]
df = pd.DataFrame(
    [
        {SOURCE: names[i], TARGET: names[j], VALUE: flows[i][j]}
        for i in range(len(names))
        for j in range(len(names))
        if flows[i][j] > 0
    ]
)

# Plot: reads only df and the constants above
# Columns of the polygon and label tables derived below
PX, PY, GID = "x", "y", "gid"
ENTITY = "Continent"

continents = list(dict.fromkeys(df[SOURCE].tolist() + df[TARGET].tolist()))
n = len(continents)
flow_matrix = np.nan_to_num(
    df.pivot_table(index=SOURCE, columns=TARGET, values=VALUE, sort=False, aggfunc="sum")
    .reindex(index=continents, columns=continents)
    .to_numpy()
)

# Chord layout — each entity occupies an arc proportional to its total outflow,
# subdivided into one slice per destination (d3-style chord geometry)
group_value = flow_matrix.sum(axis=1)
total = group_value.sum()
pad = 0.05  # angular gap between adjacent entity arcs (radians)
scale = (2 * np.pi - n * pad) / total

sub_start = np.zeros((n, n))
sub_end = np.zeros((n, n))
group_a0 = np.zeros(n)
group_a1 = np.zeros(n)

angle = np.pi / 2  # start at the top of the circle
for i in range(n):
    group_a0[i] = angle
    cursor = angle
    for j in range(n):
        sub_start[i, j] = cursor
        cursor += flow_matrix[i, j] * scale
        sub_end[i, j] = cursor
    group_a1[i] = cursor
    angle = cursor + pad

# Radii: ribbons attach at R_IN; the entity arc band sits between R_IN and R_OUT
R_IN = 1.0
R_OUT = 1.08
R_LABEL = 1.14

# Outer entity arc bands (filled annular sectors)
arc_x, arc_y, arc_gid, arc_entity = [], [], [], []
for i in range(n):
    span = group_a1[i] - group_a0[i]
    steps = max(8, int(span / 0.02))
    outer = np.linspace(group_a0[i], group_a1[i], steps)
    inner = outer[::-1]
    xs = np.concatenate([R_OUT * np.cos(outer), R_IN * np.cos(inner)])
    ys = np.concatenate([R_OUT * np.sin(outer), R_IN * np.sin(inner)])
    arc_x.extend(xs)
    arc_y.extend(ys)
    arc_gid.extend([f"arc{i}"] * len(xs))
    arc_entity.extend([continents[i]] * len(xs))

arcs_df = pd.DataFrame({PX: arc_x, PY: arc_y, GID: arc_gid, ENTITY: arc_entity})

# Ribbons — one per entity pair, ends curve through the circle centre.
# The dominant flow direction gives the ribbon its colour (its source entity).
rib_x, rib_y, rib_gid, rib_entity = [], [], [], []
t = np.linspace(0.0, 1.0, 28)  # quadratic Bezier parameter (control point = origin)
for i in range(n):
    for j in range(i + 1, n):
        if flow_matrix[i, j] == 0 and flow_matrix[j, i] == 0:
            continue
        src, dst = (i, j) if flow_matrix[i, j] >= flow_matrix[j, i] else (j, i)

        s0, s1 = sub_start[src, dst], sub_end[src, dst]
        d0, d1 = sub_start[dst, src], sub_end[dst, src]

        # source arc
        s_arc = np.linspace(s0, s1, 16)
        px = list(R_IN * np.cos(s_arc))
        py = list(R_IN * np.sin(s_arc))
        # Bezier from source end to destination start (curving through origin)
        x0, y0 = R_IN * np.cos(s1), R_IN * np.sin(s1)
        x1, y1 = R_IN * np.cos(d0), R_IN * np.sin(d0)
        px.extend((1 - t) ** 2 * x0 + t**2 * x1)
        py.extend((1 - t) ** 2 * y0 + t**2 * y1)
        # destination arc
        d_arc = np.linspace(d0, d1, 16)
        px.extend(R_IN * np.cos(d_arc))
        py.extend(R_IN * np.sin(d_arc))
        # Bezier back from destination end to source start
        x0, y0 = R_IN * np.cos(d1), R_IN * np.sin(d1)
        x1, y1 = R_IN * np.cos(s0), R_IN * np.sin(s0)
        px.extend((1 - t) ** 2 * x0 + t**2 * x1)
        py.extend((1 - t) ** 2 * y0 + t**2 * y1)

        rid = f"rib{src}_{dst}"
        rib_x.extend(px)
        rib_y.extend(py)
        rib_gid.extend([rid] * len(px))
        rib_entity.extend([continents[src]] * len(px))

ribbons_df = pd.DataFrame({PX: rib_x, PY: rib_y, GID: rib_gid, ENTITY: rib_entity})

# Entity labels at the arc midpoints
mid = (group_a0 + group_a1) / 2
labels_df = pd.DataFrame({PX: R_LABEL * np.cos(mid), PY: R_LABEL * np.sin(mid), ENTITY: continents})
# Anchor each label on the side facing away from the ring so long names never reach inward
labels_df["ha"] = np.where(np.cos(mid) > 0.3, "left", np.where(np.cos(mid) < -0.3, "right", "center"))
labels_df["va"] = np.where(np.abs(np.cos(mid)) <= 0.3, np.where(np.sin(mid) > 0, "bottom", "top"), "center")
label_layers = [
    geom_text(g, aes(x=PX, y=PY, label=ENTITY), color=INK, size=9, fontweight="bold", ha=ha, va=va)
    for (ha, va), g in labels_df.groupby(["ha", "va"])
]

# Keep the legend / fill order stable
arcs_df[ENTITY] = pd.Categorical(arcs_df[ENTITY], categories=continents)
ribbons_df[ENTITY] = pd.Categorical(ribbons_df[ENTITY], categories=continents)

plot = (
    ggplot()
    + geom_polygon(arcs_df, aes(x=PX, y=PY, group=GID, fill=ENTITY), color=PAGE_BG, size=0.2)
    + geom_polygon(ribbons_df, aes(x=PX, y=PY, group=GID, fill=ENTITY), color=PAGE_BG, size=0.15, alpha=0.6)
    + label_layers
    + scale_fill_manual(values=IMPRINT_PALETTE, limits=continents)
    + coord_fixed(ratio=1, xlim=(-1.45, 1.45), ylim=(-1.45, 1.45))
    + labs(title="chord-basic · python · plotnine · anyplot.ai")
    + theme_void()
    + theme(
        figure_size=(6, 6),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        legend_position="none",
        plot_title=element_text(size=12, color=INK, ha="center", margin={"t": 12, "b": 8}),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in", verbose=False)
