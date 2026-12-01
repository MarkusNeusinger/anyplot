"""anyplot.ai
feynman-basic: Feynman Diagram for Particle Interactions
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-26
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    arrow,
    coord_fixed,
    element_rect,
    element_text,
    geom_label,
    geom_path,
    geom_point,
    geom_segment,
    geom_text,
    gggrid,
    ggplot,
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
    scale_color_identity,
    theme,
    theme_void,
    xlim,
    ylim,
)


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — particle type colors (canonical order, first series = brand green)
FERMION_COLOR = "#009E73"  # brand green — fermions (top quark loops)
HIGGS_COLOR = "#C475FD"  # lavender — Higgs scalar boson (dashed)
GLUON_COLOR = "#4467A3"  # blue — gluons (curly, looped)
PHOTON_COLOR = "#BD8233"  # ochre — photons (wavy)

# Columns shared by every layer's table (schematic coordinates, no data axes)
X = "x"  # role: extra
Y = "y"  # role: extra
XEND = "xend"  # role: extra
YEND = "yend"  # role: extra
GROUP = "grp"  # role: extra
LABEL = "label"  # role: extra
ARROWED = "arrowed"  # role: extra

# Data: schematic layout of gg → H → γγ on a 16 × 9 plane (time runs left to right)
# Triangle 1 (top-quark loop): A1 and A2 take the gluons, H1 emits the Higgs
# Triangle 2 (top-quark loop): H2 absorbs the Higgs, B1 and B2 emit the photons
verts = {"A1": (4.2, 6.2), "A2": (4.2, 2.8), "H1": (6.4, 4.5), "H2": (9.6, 4.5), "B1": (11.8, 6.2), "B2": (11.8, 2.8)}
loop_orders = [("A1", "H1", "A2"), ("H2", "B1", "B2")]  # arrows run clockwise around both loops
gluon_starts = {"A1": (1.8, 7.7), "A2": (1.8, 1.3)}  # gluon in → vertex
photon_ends = {"B1": (14.2, 7.7), "B2": (14.2, 1.3)}  # vertex → photon out
label_off = 0.6  # distance of a particle label from its line

# Fermion edges, each split in two so the arrowhead sits at the middle of the edge
fermion_rows, quark_labels = [], []
for order in loop_orders:
    pts = np.array([verts[v] for v in order])
    centroid = pts.mean(axis=0)
    for i in range(3):
        p0, p1 = pts[i], pts[(i + 1) % 3]
        mid = (p0 + p1) / 2
        fermion_rows.append((p0[0], p0[1], mid[0], mid[1], True))
        fermion_rows.append((mid[0], mid[1], p1[0], p1[1], False))
        out = (mid - centroid) / np.hypot(*(mid - centroid))
        quark_labels.append((mid[0] + label_off * out[0], mid[1] + label_off * out[1], "t"))
fermion_df = pd.DataFrame(fermion_rows, columns=[X, Y, XEND, YEND, ARROWED])
fermion_df["particle"] = "top quark"

# Higgs propagator between the two triangles
higgs_df = pd.DataFrame({X: [verts["H1"][0]], Y: [verts["H1"][1]], XEND: [verts["H2"][0]], YEND: [verts["H2"][1]]})

# Curly gluon lines (looped coil) and wavy photon lines, drawn as paths along each line
gluon_rows, photon_rows, ext_labels = [], [], []
for k, (name, start) in enumerate(gluon_starts.items()):
    p0, p1 = np.array(start), np.array(verts[name])
    d = p1 - p0
    length = np.hypot(*d)
    u, n = d / length, np.array([-d[1], d[0]]) / length
    t = np.linspace(0, 1, 700)
    phi = 2 * np.pi * 6 * t
    along = t * length + 1.5 * (length / 6) / (2 * np.pi) * (1 - np.cos(phi))
    perp = 0.3 * np.sin(phi)
    pts = p0 + np.outer(along, u) + np.outer(perp, n)
    gluon_rows += [(px, py, k) for px, py in pts]
    lab = p0 - label_off * u
    ext_labels.append((lab[0], lab[1], "g"))
for k, (name, end) in enumerate(photon_ends.items()):
    p0, p1 = np.array(verts[name]), np.array(end)
    d = p1 - p0
    length = np.hypot(*d)
    u, n = d / length, np.array([-d[1], d[0]]) / length
    t = np.linspace(0, 1, 500)
    pts = p0 + np.outer(t * length, u) + np.outer(0.26 * np.sin(2 * np.pi * 5 * t), n)
    photon_rows += [(px, py, k) for px, py in pts]
    lab = p1 + label_off * u
    ext_labels.append((lab[0], lab[1], "γ"))
gluon_df = pd.DataFrame(gluon_rows, columns=[X, Y, GROUP])
photon_df = pd.DataFrame(photon_rows, columns=[X, Y, GROUP])

# Vertex dots (interactive tooltips in HTML export)
vertex_df = pd.DataFrame(
    {
        X: [v[0] for v in verts.values()],
        Y: [v[1] for v in verts.values()],
        "vertex": [
            f"{name}: {desc}"
            for name, desc in zip(
                verts, ["gluon in", "gluon in", "Higgs out", "Higgs in", "photon out", "photon out"], strict=True
            )
        ],
    }
)

# Particle labels: external legs, quark loop edges and the Higgs
higgs_mid = ((verts["H1"][0] + verts["H2"][0]) / 2, verts["H1"][1] + label_off)
labels_df = pd.DataFrame(ext_labels + quark_labels + [(*higgs_mid, "H")], columns=[X, Y, LABEL])

# Time arrow
time_df = pd.DataFrame({X: [5.8], XEND: [10.2], Y: [0.9], YEND: [0.9]})
time_lbl = pd.DataFrame({X: [8.0], Y: [0.4], LABEL: ["time"]})

# Key: one sample per line style, all four are drawn in the diagram
key_x0, key_len = 6.4, 1.3
key_top, key_dy = 8.5, 0.6
key_fermion = pd.DataFrame({X: [key_x0], XEND: [key_x0 + key_len], Y: [key_top], YEND: [key_top]})
key_higgs = pd.DataFrame({X: [key_x0], XEND: [key_x0 + key_len], Y: [key_top - key_dy], YEND: [key_top - key_dy]})
tk = np.linspace(0, 1, 300)
key_photon = pd.DataFrame(
    {X: key_x0 + tk * key_len, Y: key_top - 2 * key_dy + 0.14 * np.sin(2 * np.pi * 3 * tk), GROUP: 1}
)
key_phi = 2 * np.pi * 3 * tk
key_gluon = pd.DataFrame(
    {
        X: key_x0 + tk * key_len + 1.5 * (key_len / 3) / (2 * np.pi) * (1 - np.cos(key_phi)),
        Y: key_top - 3 * key_dy + 0.15 * np.sin(key_phi),
        GROUP: 1,
    }
)
key_text = pd.DataFrame(
    {
        X: [key_x0 + key_len + 0.3] * 4,
        Y: [key_top - i * key_dy for i in range(4)],
        LABEL: ["Fermion (t)", "Higgs (H)", "Photon (γ)", "Gluon (g)"],
    }
)

# Plot
title = "feynman-basic · python · letsplot · anyplot.ai"

anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    plot_title=element_text(size=16, color=INK_SOFT),
    plot_margin=[20, 15, 15, 15],
    legend_position="none",
)

arrowed = fermion_df[fermion_df[ARROWED]]
plain = fermion_df[~fermion_df[ARROWED]]

plot = (
    ggplot()
    + theme_void()
    # Higgs scalar boson: dashed
    + geom_segment(
        data=higgs_df, mapping=aes(x=X, y=Y, xend=XEND, yend=YEND), size=2.5, color=HIGGS_COLOR, linetype="dashed"
    )
    # Top-quark loops: solid lines, native arrow() at the middle of each edge
    + geom_segment(data=plain, mapping=aes(x=X, y=Y, xend=XEND, yend=YEND), size=2.5, color=FERMION_COLOR)
    + geom_segment(
        data=arrowed,
        mapping=aes(x=X, y=Y, xend=XEND, yend=YEND),
        size=2.5,
        color=FERMION_COLOR,
        arrow=arrow(angle=20, length=12, type="closed"),
        tooltips=layer_tooltips().line("@particle"),
    )
    + scale_color_identity()
    # Gluons (curly, looped) and photons (wavy) as paths
    + geom_path(data=gluon_df, mapping=aes(x=X, y=Y, group=GROUP), size=2.5, color=GLUON_COLOR)
    + geom_path(data=photon_df, mapping=aes(x=X, y=Y, group=GROUP), size=2.5, color=PHOTON_COLOR)
    # Vertex dots with interactive hover
    + geom_point(
        data=vertex_df, mapping=aes(x=X, y=Y), size=9, color=INK, shape=16, tooltips=layer_tooltips().line("@vertex")
    )
    # Particle labels with rounded backgrounds
    + geom_label(
        data=labels_df,
        mapping=aes(x=X, y=Y, label=LABEL),
        fill=ELEVATED_BG,
        size=6,
        color=INK_SOFT,
        fontface="italic",
        label_padding=0.25,
        label_r=0.15,
        label_size=0.3,
        alpha=1.0,
    )
    # Time arrow
    + geom_segment(
        data=time_df,
        mapping=aes(x=X, y=Y, xend=XEND, yend=YEND),
        size=0.8,
        color=INK_SOFT,
        arrow=arrow(angle=20, length=7, type="open"),
    )
    + geom_text(data=time_lbl, mapping=aes(x=X, y=Y, label=LABEL), size=5, color=INK_SOFT, fontface="italic")
    # Key
    + geom_segment(
        data=key_fermion,
        mapping=aes(x=X, y=Y, xend=XEND, yend=YEND),
        size=1.8,
        color=FERMION_COLOR,
        arrow=arrow(angle=20, length=6, type="closed"),
    )
    + geom_segment(
        data=key_higgs, mapping=aes(x=X, y=Y, xend=XEND, yend=YEND), size=1.8, color=HIGGS_COLOR, linetype="dashed"
    )
    + geom_path(data=key_photon, mapping=aes(x=X, y=Y, group=GROUP), size=1.8, color=PHOTON_COLOR)
    + geom_path(data=key_gluon, mapping=aes(x=X, y=Y, group=GROUP), size=1.8, color=GLUON_COLOR)
    + geom_text(data=key_text, mapping=aes(x=X, y=Y, label=LABEL), size=5, color=INK_SOFT, hjust=0)
    + coord_fixed(ratio=1)
    + xlim(0.3, 15.7)
    + ylim(0.0, 9.0)
    + labs(title=title)
    + anyplot_theme
    + ggsize(800, 450)
)

# The fixed aspect leaves canvas strips transparent; a one-panel grid paints the page color
plot = gggrid([plot]) + ggsize(800, 450) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
