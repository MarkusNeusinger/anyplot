"""anyplot.ai
feynman-basic: Feynman Diagram for Particle Interactions
Library: plotnine 0.15.5 | Python 3.13.13
Quality: pending | Updated: 2026-06-03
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
    annotate,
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
    scale_color_manual,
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
COL_FERMION = "#009E73"  # position 1: brand green (electrons, muons)
COL_PHOTON = "#C475FD"  # position 2: lavender (virtual photon)
COL_GLUON = "#4467A3"  # position 3: blue (gluon leg in legend)
COL_BOSON = "#BD8233"  # position 4: ochre (scalar boson leg in legend)

# Columns: the schematic layout tables share these names
X = "x"  # role: extra
Y = "y"  # role: extra
X_END = "xend"  # role: extra
Y_END = "yend"  # role: extra
LABEL = "label"  # role: extra
KIND = "ptype"  # role: extra

# Data: schematic layout of e- e+ -> gamma -> mu- mu+ (vertices are laid out, not measured)
v1x, v1y = 3.0, 3.5
v2x, v2y = 7.0, 3.5

# Fermion segments with Feynman arrow conventions:
# particles (e-, mu-) point forward in time, antiparticles (e+, mu+) backward
fermion_particles = pd.DataFrame({X: [0.5, v2x], Y: [5.8, v2y], X_END: [v1x, 9.5], Y_END: [v1y, 5.8]})
fermion_antiparticles = pd.DataFrame({X: [v1x, 9.5], Y: [v1y, 1.2], X_END: [0.5, v2x], Y_END: [1.2, v2y]})

# Fermion labels next to the line endpoints
fermion_labels = pd.DataFrame({X: [0.3, 0.3, 9.7, 9.7], Y: [6.25, 0.75, 6.25, 0.75], LABEL: ["e⁻", "e⁺", "μ⁻", "μ⁺"]})

# Wavy photon propagator between the vertices
n_waves, amp = 7, 0.35
t_ph = np.linspace(0, 1, n_waves * 40)
photon_df = pd.DataFrame({X: v1x + (v2x - v1x) * t_ph, Y: v1y + amp * np.sin(2 * np.pi * n_waves * t_ph)})
photon_label = pd.DataFrame({X: [(v1x + v2x) / 2], Y: [v1y + 0.75], LABEL: ["γ"]})

# Vertex interaction dots
vertex_df = pd.DataFrame({X: [v1x, v2x], Y: [v1y, v2y], KIND: ["vertex", "vertex"]})

# Line-style key: four particle line styles at the bottom
leg_y = -0.5
leg_len = 1.5

leg_fermion = pd.DataFrame({X: [0.3], Y: [leg_y], X_END: [0.3 + leg_len], Y_END: [leg_y]})

t_lp = np.linspace(0, 1, 120)
leg_photon_df = pd.DataFrame({X: 2.8 + leg_len * t_lp, Y: leg_y + 0.2 * np.sin(2 * np.pi * 4 * t_lp)})

t_gl = np.linspace(0, 1, 400)
n_loops = 7
gluon_base_x = 5.5 + leg_len * t_gl
gluon_loop_x = 0.12 * np.sin(2 * np.pi * n_loops * t_gl)
gluon_loop_y = 0.35 * np.abs(np.sin(np.pi * n_loops * t_gl))
leg_gluon_df = pd.DataFrame({X: gluon_base_x + gluon_loop_x, Y: leg_y - 0.05 + gluon_loop_y})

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
df = vertex_df

# Plot
plot = (
    ggplot()
    # Particle fermion lines (arrows forward in time)
    + geom_segment(
        data=fermion_particles,
        mapping=aes(x=X, y=Y, xend=X_END, yend=Y_END),
        size=2.0,
        color=COL_FERMION,
        arrow=arrow(length=0.18, type="closed"),
    )
    # Antiparticle fermion lines (arrows backward in time)
    + geom_segment(
        data=fermion_antiparticles,
        mapping=aes(x=X, y=Y, xend=X_END, yend=Y_END),
        size=2.0,
        color=COL_FERMION,
        arrow=arrow(length=0.18, type="closed"),
    )
    # Photon wavy propagator
    + geom_path(data=photon_df, mapping=aes(x=X, y=Y), size=2.0, color=COL_PHOTON)
    # Vertex interaction points
    + geom_point(data=df, mapping=aes(x=X, y=Y, color=KIND), size=8, show_legend=False)
    + scale_color_manual(values={"vertex": INK})
    # Particle labels
    + geom_text(data=fermion_labels, mapping=aes(x=X, y=Y, label=LABEL), size=5, color=COL_FERMION, fontweight="bold")
    + geom_text(data=photon_label, mapping=aes(x=X, y=Y, label=LABEL), size=5, color=COL_PHOTON, fontweight="bold")
    # Time axis arrow
    + geom_segment(
        data=time_arrow_df,
        mapping=aes(x=X, y=Y, xend=X_END, yend=Y_END),
        size=0.8,
        color=INK_SOFT,
        arrow=arrow(length=0.1, type="open"),
    )
    + geom_text(data=time_label_df, mapping=aes(x=X, y=Y, label=LABEL), size=3.5, color=INK_MUTED, fontstyle="italic")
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
    + geom_text(data=legend_labels, mapping=aes(x=X, y=Y, label=LABEL), size=3.5, color=INK_SOFT)
    # Process subtitle annotation
    + annotate("text", x=5.0, y=6.8, label="e⁻e⁺ → γ → μ⁻μ⁺", size=3.5, color=INK_SOFT, fontstyle="italic")
    + scale_x_continuous(limits=(-0.5, 10.5), expand=(0, 0.2))
    + scale_y_continuous(limits=(-1.5, 7.5), expand=(0, 0.1))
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

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
