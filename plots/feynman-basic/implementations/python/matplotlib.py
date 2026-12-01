"""anyplot.ai
feynman-basic: Feynman Diagram for Particle Interactions
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

import os

import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D


THEME = os.getenv("ANYPLOT_THEME", "light")

# Theme-adaptive chrome — Imprint palette
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Particle types take palette positions 1–4
PARTICLE_COLORS = {
    "fermion": IMPRINT_PALETTE[0],
    "photon": IMPRINT_PALETTE[1],
    "gluon": IMPRINT_PALETTE[2],
    "boson": IMPRINT_PALETTE[3],
}

# Data: replace this block with your own vertices and propagators
# One process: gluon fusion into a Higgs boson that decays into two photons (gg -> H -> gamma gamma).
# Two top-quark triangles; the arrows run around each loop in one direction. Positions are schematic.
vertices = {"a": (3.6, 5.5), "b": (3.6, 2.5), "c": (6.2, 4.0), "d": (9.8, 4.0), "e": (12.4, 5.5), "f": (12.4, 2.5)}

# "side" = +1 / -1 puts the label on the left / right of the line's direction of travel
propagators = [
    {"from": (0.8, 6.7), "to": "a", "type": "gluon", "label": r"$g$", "side": 1},
    {"from": (0.8, 1.3), "to": "b", "type": "gluon", "label": r"$g$", "side": -1},
    {"from": "a", "to": "c", "type": "fermion", "label": r"$t$", "side": 1},
    {"from": "c", "to": "b", "type": "fermion", "label": r"$t$", "side": 1},
    {"from": "b", "to": "a", "type": "fermion", "label": r"$t$", "side": 1},
    {"from": "c", "to": "d", "type": "boson", "label": r"$H$", "side": 1},
    {"from": "d", "to": "e", "type": "fermion", "label": r"$t$", "side": 1},
    {"from": "e", "to": "f", "type": "fermion", "label": r"$t$", "side": 1},
    {"from": "f", "to": "d", "type": "fermion", "label": r"$t$", "side": 1},
    {"from": "e", "to": (15.2, 6.7), "type": "photon", "label": r"$\gamma$", "side": 1},
    {"from": "f", "to": (15.2, 1.3), "type": "photon", "label": r"$\gamma$", "side": -1},
]

# Plot: reads only the vertices and propagators above
# Canvas: landscape 3200×1800 px (figsize=(8, 4.5), dpi=400)
fig = plt.figure(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax = fig.add_axes([0.02, 0.14, 0.96, 0.76])
ax.set_facecolor(PAGE_BG)
ax.set_xlim(-1.0, 17.0)
ax.set_ylim(0.0, 8.0)
ax.set_aspect("equal")

for prop in propagators:
    sx, sy = vertices.get(prop["from"], prop["from"])
    ex, ey = vertices.get(prop["to"], prop["to"])
    mx, my = (sx + ex) / 2, (sy + ey) / 2
    dx, dy = ex - sx, ey - sy
    length = np.hypot(dx, dy)
    ux, uy = dx / length, dy / length
    px, py = -uy, ux  # left-hand perpendicular unit vector
    color = PARTICLE_COLORS[prop["type"]]
    t = np.linspace(0, 1, 3000)

    if prop["type"] == "fermion":
        ax.plot([sx, ex], [sy, ey], color=color, lw=2.5, solid_capstyle="round", zorder=2)
        # Arrowhead at the midpoint, pointing along the direction of travel
        ax.annotate(
            "",
            xy=(mx + ux * 0.15, my + uy * 0.15),
            xytext=(mx - ux * 0.15, my - uy * 0.15),
            arrowprops={
                "arrowstyle": "-|>",
                "color": color,
                "lw": 2.5,
                "mutation_scale": 20,
                "shrinkA": 0,
                "shrinkB": 0,
            },
            zorder=3,
        )
        offset = 0.6

    elif prop["type"] == "photon":
        waves = round(length * 1.3)
        wave = 0.22 * np.sin(2 * np.pi * waves * t) * np.sin(np.pi * t) ** 0.3
        ax.plot(sx + t * dx + wave * px, sy + t * dy + wave * py, color=color, lw=2.5, solid_capstyle="round")
        offset = 0.75

    elif prop["type"] == "gluon":
        loops = round(length * 1.4)
        phase = 2 * np.pi * loops * t
        envelope = np.sin(np.pi * t) ** 0.4
        along = -0.22 * np.sin(phase) * envelope
        across = 0.32 * np.cos(phase) * envelope
        ax.plot(
            sx + t * dx + along * ux + across * px,
            sy + t * dy + along * uy + across * py,
            color=color,
            lw=2.5,
            solid_capstyle="round",
        )
        offset = 0.8

    else:  # scalar boson
        ax.plot([sx, ex], [sy, ey], color=color, lw=2.5, linestyle=(0, (4, 2.5)), dash_capstyle="round")
        offset = 0.55

    ax.text(
        mx + px * offset * prop["side"],
        my + py * offset * prop["side"],
        prop["label"],
        fontsize=14,
        ha="center",
        va="center",
        color=color,
    )

# Vertex dots (theme-adaptive ink); page-colored halo keeps the dot readable where lines meet
for vx, vy in vertices.values():
    (dot,) = ax.plot(vx, vy, "o", color=INK, markersize=9, zorder=5)
    dot.set_path_effects([pe.withStroke(linewidth=2, foreground=PAGE_BG)])

# Time arrow
ax.annotate("", xy=(15.5, 0.35), xytext=(0.5, 0.35), arrowprops={"arrowstyle": "->", "color": INK_MUTED, "lw": 1.2})
ax.text(8.0, 0.2, "time", fontsize=10, ha="center", va="top", color=INK_MUTED, fontstyle="italic")

ax.set_title("feynman-basic · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", pad=6, color=INK)
ax.axis("off")

# Key: one entry per line style, frameless
legend_handles = [
    Line2D([0], [0], color=PARTICLE_COLORS["fermion"], lw=2.5, marker=">", markersize=6, label="Fermion"),
    Line2D([0], [0], color=PARTICLE_COLORS["photon"], lw=2.5, label="Photon"),
    Line2D([0], [0], color=PARTICLE_COLORS["gluon"], lw=2.5, label="Gluon"),
    Line2D([0], [0], color=PARTICLE_COLORS["boson"], lw=2.5, linestyle=(0, (4, 2.5)), label="Scalar boson"),
    Line2D([0], [0], marker="o", color=PAGE_BG, markerfacecolor=INK, markersize=7, lw=0, label="Vertex"),
]
leg = ax.legend(
    handles=legend_handles,
    fontsize=8,
    loc="upper center",
    ncol=5,
    frameon=False,
    handlelength=2.5,
    columnspacing=1.8,
    bbox_to_anchor=(0.5, -0.02),
    bbox_transform=ax.transAxes,
)
plt.setp(leg.get_texts(), color=INK_SOFT)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
