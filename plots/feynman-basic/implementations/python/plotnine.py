"""anyplot.ai
feynman-basic: Feynman Diagram for Particle Interactions
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

import os
import sys


# This file is named plotnine.py; remove its directory from sys.path so the
# installed plotnine package is found instead of this script.
_here = os.path.abspath(os.path.dirname(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != _here]
del _here

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    arrow,
    coord_fixed,
    element_rect,
    element_text,
    geom_path,
    geom_point,
    geom_segment,
    geom_text,
    ggplot,
    labs,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_void,
)


# Theme-adaptive chrome tokens (Imprint palette, canonical)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Particle type colors: Imprint palette positions 1-4, canonical order
COL_FERMION = "#009E73"  # position 1: brand green (top quarks)
COL_PHOTON = "#C475FD"  # position 2: lavender (photons)
COL_GLUON = "#4467A3"  # position 3: blue (gluons)
COL_BOSON = "#BD8233"  # position 4: ochre (Higgs boson)

# Columns: the schematic layout tables share these names
X = "x"  # role: extra
Y = "y"  # role: extra
X_END = "xend"  # role: extra
Y_END = "yend"  # role: extra
LABEL = "label"  # role: extra


def line_path(p0, p1, kind, n, amp, points=400):
    """Path from p0 to p1: a wave (sine) or a gluon coil (looped), ending exactly on both points."""
    t = np.linspace(0, 1, points)
    d = np.array(p1) - np.array(p0)
    length = np.hypot(*d)
    u, v = d / length, np.array([-d[1], d[0]]) / length
    phase = 2 * np.pi * n * t
    if kind == "wave":
        along, perp = length * t, amp * np.sin(phase)
    else:
        along, perp = length * t - 0.3 * amp * np.sin(phase) / 0.22, amp * (1 - np.cos(phase))
    xy = np.outer(along, u) + np.outer(perp, v) + np.array(p0)
    return pd.DataFrame({X: xy[:, 0], Y: xy[:, 1]})


# Data: schematic layout of gg -> H -> gamma gamma (vertices are laid out, not measured)
vertices = {"A": (2.7, 4.7), "B": (2.7, 2.5), "C": (4.2, 3.6), "D": (5.8, 3.6), "E": (7.3, 4.7), "F": (7.3, 2.5)}
vertex_df = pd.DataFrame(list(vertices.values()), columns=[X, Y])

# Two top-quark triangles; the fermion arrows circulate clockwise in each loop
loop_edges = [("A", "C"), ("C", "B"), ("B", "A"), ("D", "E"), ("E", "F"), ("F", "D")]
quarks = pd.DataFrame([(*vertices[a], *vertices[b]) for a, b in loop_edges], columns=[X, Y, X_END, Y_END])
# The arrowhead sits at each line's midpoint, clear of the vertex dots
mid_x = (quarks[X] + quarks[X_END]) / 2
mid_y = (quarks[Y] + quarks[Y_END]) / 2
quarks_first = quarks.copy()
quarks_first[X_END] = mid_x
quarks_first[Y_END] = mid_y
quarks_second = quarks.copy()
quarks_second[X] = mid_x
quarks_second[Y] = mid_y

# Higgs propagator between the triangles
higgs = pd.DataFrame(
    {X: [vertices["C"][0]], Y: [vertices["C"][1]], X_END: [vertices["D"][0]], Y_END: [vertices["D"][1]]}
)

# External legs: two gluons in, two photons out
gluon_paths = [
    line_path((0.6, 6.0), vertices["A"], "coil", 5, 0.16),
    line_path((0.6, 1.2), vertices["B"], "coil", 5, 0.16),
]
photon_paths = [
    line_path(vertices["E"], (9.4, 6.0), "wave", 5, 0.2),
    line_path(vertices["F"], (9.4, 1.2), "wave", 5, 0.2),
]

# Particle labels next to their own lines; "t" sits outside each triangle edge
centers = {"left": (3.2, 3.6), "right": (6.8, 3.6)}
t_labels = []
for (a, b), side in zip(loop_edges, ["left"] * 3 + ["right"] * 3, strict=True):
    mx = (vertices[a][0] + vertices[b][0]) / 2
    my = (vertices[a][1] + vertices[b][1]) / 2
    cx, cy = centers[side]
    norm = np.hypot(mx - cx, my - cy)
    t_labels.append((mx + 0.35 * (mx - cx) / norm, my + 0.35 * (my - cy) / norm, "t"))
t_label_df = pd.DataFrame(t_labels, columns=[X, Y, LABEL])
particle_labels = pd.DataFrame(
    {X: [0.3, 0.3, 9.7, 9.7, 5.0], Y: [6.4, 0.8, 6.4, 0.8, 4.2], LABEL: ["g", "g", "γ", "γ", "H"]}
)

# Line-style key: four particle line styles at the bottom
leg_y = -0.5
leg_len = 1.5

leg_fermion = pd.DataFrame({X: [0.3], Y: [leg_y], X_END: [0.3 + leg_len], Y_END: [leg_y]})
leg_photon_df = line_path((2.8, leg_y), (2.8 + leg_len, leg_y), "wave", 4, 0.2)
leg_gluon_df = line_path((5.5, leg_y - 0.05), (5.5 + leg_len, leg_y - 0.05), "coil", 4, 0.16)
leg_boson = pd.DataFrame({X: [8.0], Y: [leg_y], X_END: [8.0 + leg_len], Y_END: [leg_y]})

legend_labels = pd.DataFrame(
    {
        X: [0.3 + leg_len / 2, 2.8 + leg_len / 2, 5.5 + leg_len / 2, 8.0 + leg_len / 2],
        Y: [leg_y - 0.65] * 4,
        LABEL: ["Fermion", "Photon", "Gluon", "Scalar Boson"],
    }
)

# Time axis indicator
time_arrow_df = pd.DataFrame({X: [1.5], Y: [0.3], X_END: [8.5], Y_END: [0.3]})
time_label_df = pd.DataFrame({X: [5.0], Y: [0.7], LABEL: ["time"]})
df = vertex_df  # the Data block ends in df: the vertex table

# Plot
plot = (
    ggplot()
    # Top-quark loops: arrow at each edge midpoint, circulating in one direction
    + geom_segment(
        data=quarks_first,
        mapping=aes(x=X, y=Y, xend=X_END, yend=Y_END),
        size=2.0,
        color=COL_FERMION,
        arrow=arrow(length=0.18, type="closed"),
    )
    + geom_segment(data=quarks_second, mapping=aes(x=X, y=Y, xend=X_END, yend=Y_END), size=2.0, color=COL_FERMION)
    # Higgs propagator (dashed)
    + geom_segment(
        data=higgs, mapping=aes(x=X, y=Y, xend=X_END, yend=Y_END), size=2.0, color=COL_BOSON, linetype="dashed"
    )
    # Particle labels
    + geom_text(data=t_label_df, mapping=aes(x=X, y=Y, label=LABEL), size=11, color=COL_FERMION, fontweight="bold")
    + geom_text(data=particle_labels, mapping=aes(x=X, y=Y, label=LABEL), size=14, color=INK, fontweight="bold")
    # Time axis arrow
    + geom_segment(
        data=time_arrow_df,
        mapping=aes(x=X, y=Y, xend=X_END, yend=Y_END),
        size=0.8,
        color=INK_SOFT,
        arrow=arrow(length=0.1, type="open"),
    )
    + geom_text(data=time_label_df, mapping=aes(x=X, y=Y, label=LABEL), size=9, color=INK_MUTED, fontstyle="italic")
    # Key: fermion (solid + arrow)
    + geom_segment(
        data=leg_fermion,
        mapping=aes(x=X, y=Y, xend=X_END, yend=Y_END),
        size=1.5,
        color=COL_FERMION,
        arrow=arrow(length=0.1, type="closed"),
    )
    # Key: photon (wavy)
    + geom_path(data=leg_photon_df, mapping=aes(x=X, y=Y), size=1.5, color=COL_PHOTON)
    # Key: gluon (curly loops)
    + geom_path(data=leg_gluon_df, mapping=aes(x=X, y=Y), size=1.5, color=COL_GLUON)
    # Key: scalar boson (dashed)
    + geom_segment(
        data=leg_boson, mapping=aes(x=X, y=Y, xend=X_END, yend=Y_END), size=1.5, color=COL_BOSON, linetype="dashed"
    )
    + geom_text(data=legend_labels, mapping=aes(x=X, y=Y, label=LABEL), size=9, color=INK_SOFT)
    + scale_x_continuous(limits=(-0.5, 10.5), expand=(0, 0.2))
    + scale_y_continuous(limits=(-1.5, 7.0), expand=(0, 0.1))
    + coord_fixed(ratio=1)
    + labs(title="feynman-basic · python · plotnine · anyplot.ai")
    + theme_void()
    + theme(
        figure_size=(8, 4.5),
        plot_title=element_text(size=12, ha="center", fontweight="bold", margin={"b": 8}, color=INK),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_margin=0.02,
    )
)

# External legs (gluon coils in, photon waves out)
for path_df in gluon_paths:
    plot += geom_path(data=path_df, mapping=aes(x=X, y=Y), size=2.0, color=COL_GLUON)
for path_df in photon_paths:
    plot += geom_path(data=path_df, mapping=aes(x=X, y=Y), size=2.0, color=COL_PHOTON)
# Vertex interaction points on top of every line end
plot += geom_point(data=df, mapping=aes(x=X, y=Y), size=8, color=INK)

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
