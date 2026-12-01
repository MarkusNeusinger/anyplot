"""anyplot.ai
feynman-basic: Feynman Diagram for Particle Interactions
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

import os

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch


THEME = os.getenv("ANYPLOT_THEME", "light")

# Theme-adaptive chrome — Imprint palette
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Particle types take palette positions 1–4
COLORS = {
    "fermion": IMPRINT_PALETTE[0],
    "photon": IMPRINT_PALETTE[1],
    "gluon": IMPRINT_PALETTE[2],
    "boson": IMPRINT_PALETTE[3],
}


def squiggle(kind, start, end):
    """Points of a wavy (photon) or curly (gluon) line from start to end."""
    (sx, sy), (ex, ey) = start, end
    dx, dy = ex - sx, ey - sy
    length = np.hypot(dx, dy)
    ux, uy = dx / length, dy / length
    t = np.linspace(0, 1, 1500)
    if kind == "photon":
        along, across = 0, 0.28 * np.sin(2 * np.pi * round(1.5 * length) * t)
    else:
        phase = 2 * np.pi * round(1.8 * length) * t
        envelope = np.sin(np.pi * t) ** 0.4
        along, across = -0.34 * np.sin(phase) * envelope, 0.3 * np.cos(phase) * envelope
    return sx + t * dx + along * ux - across * uy, sy + t * dy + along * uy + across * ux


# Data: replace this block with your own vertices and propagators
# One process, gg -> H -> gamma gamma: two gluons fuse through a top-quark loop into a Higgs,
# which decays through a second top-quark loop into two photons. Positions are schematic.
vertices = {"a": (3.6, 6.2), "b": (3.6, 2.8), "c": (6.2, 4.5), "d": (9.8, 4.5), "e": (12.4, 6.2), "f": (12.4, 2.8)}

# "side" puts the label on the left (+1) or right (-1) of the line's direction
propagators = [
    {"from": (0.6, 7.6), "to": "a", "type": "gluon", "label": r"$g$", "side": 1},
    {"from": (0.6, 1.4), "to": "b", "type": "gluon", "label": r"$g$", "side": -1},
    {"from": "a", "to": "c", "type": "fermion", "label": r"$t$", "side": 1},
    {"from": "c", "to": "b", "type": "fermion", "label": r"$t$", "side": 1},
    {"from": "b", "to": "a", "type": "fermion", "label": r"$t$", "side": 1},
    {"from": "c", "to": "d", "type": "boson", "label": r"$H$", "side": 1},
    {"from": "d", "to": "e", "type": "fermion", "label": r"$t$", "side": 1},
    {"from": "e", "to": "f", "type": "fermion", "label": r"$t$", "side": 1},
    {"from": "f", "to": "d", "type": "fermion", "label": r"$t$", "side": 1},
    {"from": "e", "to": (15.4, 7.6), "type": "photon", "label": r"$\gamma$", "side": 1},
    {"from": "f", "to": (15.4, 1.4), "type": "photon", "label": r"$\gamma$", "side": -1},
]

# Key: one sample per line style used, then the vertex marker
key = [("fermion", "Fermion"), ("photon", "Photon"), ("gluon", "Gluon"), ("boson", "Scalar boson")]

# Plot: reads only the vertices, propagators and key above
# Canvas: landscape 3200×1800 px (figsize=(8, 4.5), dpi=400)
fig = plt.figure(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax = fig.add_axes([0, 0, 1, 0.93], facecolor=PAGE_BG)
ax.set_xlim(-2.0, 18.0)
ax.set_ylim(-2.5, 8.4)
ax.set_aspect("equal", adjustable="datalim")
ax.axis("off")


def draw_line(kind, start, end, zorder=2):
    """Draw one line in its particle style; fermions carry an arrowhead at the midpoint."""
    if kind in ("photon", "gluon"):
        xs, ys = squiggle(kind, start, end)
        ax.plot(xs, ys, color=COLORS[kind], lw=2.4, solid_capstyle="round", zorder=zorder)
    else:
        style = (0, (6, 3.5)) if kind == "boson" else "-"
        ax.plot(*zip(start, end, strict=True), color=COLORS[kind], lw=2.4, linestyle=style, zorder=zorder)
    if kind == "fermion":
        (sx, sy), (ex, ey) = start, end
        mx, my = (sx + ex) / 2, (sy + ey) / 2
        ux, uy = np.subtract(end, start) / np.hypot(ex - sx, ey - sy)
        ax.add_patch(
            FancyArrowPatch(
                (mx - ux * 0.05, my - uy * 0.05),
                (mx + ux * 0.05, my + uy * 0.05),
                arrowstyle="-|>",
                color=COLORS[kind],
                mutation_scale=20,
                lw=2.4,
                zorder=zorder + 1,
            )
        )


for prop in propagators:
    start = vertices[prop["from"]] if isinstance(prop["from"], str) else prop["from"]
    end = vertices[prop["to"]] if isinstance(prop["to"], str) else prop["to"]
    draw_line(prop["type"], start, end)
    ux, uy = np.subtract(end, start) / np.hypot(*np.subtract(end, start))
    offset = 0.85 if prop["type"] in ("photon", "gluon") else 0.55
    ax.text(
        (start[0] + end[0]) / 2 - uy * offset * prop["side"],
        (start[1] + end[1]) / 2 + ux * offset * prop["side"],
        prop["label"],
        fontsize=14,
        ha="center",
        va="center",
        color=COLORS[prop["type"]],
    )

# Vertex dots (theme-adaptive ink)
vx, vy = zip(*vertices.values(), strict=True)
ax.plot(vx, vy, "o", color=INK, markersize=9, zorder=6)

# Time arrow, left to right
ax.annotate("", xy=(15.0, -0.6), xytext=(1.0, -0.6), arrowprops={"arrowstyle": "->", "color": INK_MUTED, "lw": 1.2})
ax.text(8.0, -0.8, "time", fontsize=10, ha="center", va="top", color=INK_MUTED, fontstyle="italic")

# Key: a sample of each line style, drawn with the same routine as the propagators
key_x = [-1.2, 2.6, 6.4, 10.0]
for x0, (kind, name) in zip(key_x, key, strict=True):
    draw_line(kind, (x0, -1.9), (x0 + 2.0, -1.9))
    ax.text(x0 + 2.3, -1.9, name, fontsize=8, ha="left", va="center", color=INK_SOFT)
ax.plot([15.0], [-1.9], "o", color=INK, markersize=6)
ax.text(15.4, -1.9, "Vertex", fontsize=8, ha="left", va="center", color=INK_SOFT)

# Title (48 chars < 67 threshold — default 12pt)
fig.suptitle("feynman-basic · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", y=0.975, color=INK)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
