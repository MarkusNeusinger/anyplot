""" anyplot.ai
feynman-basic: Feynman Diagram for Particle Interactions
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-01
"""

import os

import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyArrowPatch


THEME = os.getenv("ANYPLOT_THEME", "light")

# Theme-adaptive chrome — Imprint palette
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Particle types take Imprint positions 1–4: line shape, color, key text and label offset (data units)
STYLES = {
    "fermion": {
        "shape": "line",
        "arrow": True,
        "linestyle": "-",
        "color": IMPRINT_PALETTE[0],
        "key": "Fermion",
        "offset": 0.55,
    },
    "photon": {
        "shape": "wave",
        "arrow": False,
        "linestyle": "-",
        "color": IMPRINT_PALETTE[1],
        "key": "Photon",
        "offset": 0.7,
    },
    "gluon": {
        "shape": "coil",
        "arrow": False,
        "linestyle": "-",
        "color": IMPRINT_PALETTE[2],
        "key": "Gluon",
        "offset": 0.8,
    },
    "boson": {
        "shape": "line",
        "arrow": False,
        "linestyle": (0, (3.2, 2.0)),
        "color": IMPRINT_PALETTE[3],
        "key": "Scalar boson",
        "offset": 0.6,
    },
}

# Columns: one row per propagator, drawn from (X0, Y0) to (X1, Y1); fermion arrows follow that direction
X0 = "x start"  # role: extra
Y0 = "y start"  # role: extra
X1 = "x end"  # role: extra
Y1 = "y end"  # role: extra
KIND = "particle type"  # role: particles
LABEL = "particle symbol"  # role: extra
SIDE = "label side"  # role: extra

# Data: replace this block with your own propagators, for example df = pd.read_csv("propagators.csv")
# One process, gg -> H -> gamma gamma: two gluons fuse through a top-quark loop into a Higgs boson,
# which decays through a second top-quark loop into two photons (6 vertices, 11 lines)
df = pd.DataFrame(
    [
        (1.0, 7.4, 3.4, 6.0, "gluon", r"$g$", 1),
        (1.0, 2.2, 3.4, 3.6, "gluon", r"$g$", -1),
        (3.4, 6.0, 6.0, 4.8, "fermion", r"$t$", 1),
        (6.0, 4.8, 3.4, 3.6, "fermion", r"$t$", 1),
        (3.4, 3.6, 3.4, 6.0, "fermion", r"$t$", 1),
        (6.0, 4.8, 10.0, 4.8, "boson", r"$H$", 1),
        (10.0, 4.8, 12.6, 6.0, "fermion", r"$t$", 1),
        (12.6, 6.0, 12.6, 3.6, "fermion", r"$t$", 1),
        (12.6, 3.6, 10.0, 4.8, "fermion", r"$t$", 1),
        (12.6, 6.0, 15.0, 7.4, "photon", r"$\gamma$", 1),
        (12.6, 3.6, 15.0, 2.2, "photon", r"$\gamma$", -1),
    ],
    columns=[X0, Y0, X1, Y1, KIND, LABEL, SIDE],
)

# Plot: reads only df and the constants above
# Canvas: landscape 3200×1800 px (figsize=(8, 4.5), dpi=400)
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
ax.set_aspect("equal")
ax.set_xlim(0.0, 16.0)
ax.set_ylim(-0.3, 9.0)
ax.axis("off")


def propagator_xy(shape, x0, y0, x1, y1):
    """Points of one propagator: wavy photon, coiled gluon, otherwise a straight line."""
    length = np.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / length, (y1 - y0) / length
    t = np.linspace(0, 1, 1500)
    base_x, base_y = x0 + t * (x1 - x0), y0 + t * (y1 - y0)
    if shape == "wave":
        wave = 0.2 * np.sin(2 * np.pi * round(length / 0.55) * t) * np.sin(np.pi * t) ** 0.3
        return base_x - uy * wave, base_y + ux * wave
    if shape == "coil":
        phase = 2 * np.pi * round(length / 0.5) * t
        envelope = np.sin(np.pi * t) ** 0.4
        along, across = -0.16 * np.sin(phase) * envelope, 0.3 * np.cos(phase) * envelope
        return base_x + ux * along - uy * across, base_y + uy * along + ux * across
    return base_x, base_y


def draw_line(kind, x0, y0, x1, y1):
    xs, ys = propagator_xy(STYLES[kind]["shape"], x0, y0, x1, y1)
    color = STYLES[kind]["color"]
    style = STYLES[kind]["linestyle"]
    ax.plot(xs, ys, color=color, lw=2.4, linestyle=style, solid_capstyle="round", dash_capstyle="butt", zorder=2)


for row in df.itertuples(index=False):
    x0, y0, x1, y1, kind, label, side = row
    draw_line(kind, x0, y0, x1, y1)
    length = np.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / length, (y1 - y0) / length
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    if STYLES[kind]["arrow"]:
        # Arrowhead at the midpoint, pointing along the line's direction
        ax.add_patch(
            FancyArrowPatch(
                (mx - ux * 0.05, my - uy * 0.05),
                (mx + ux * 0.05, my + uy * 0.05),
                arrowstyle="-|>",
                color=STYLES[kind]["color"],
                mutation_scale=22,
                lw=0,
                zorder=3,
            )
        )
    off = STYLES[kind]["offset"] * side
    ax.text(
        mx - uy * off,
        my + ux * off,
        label,
        fontsize=14,
        ha="center",
        va="center",
        color=STYLES[kind]["color"],
        path_effects=[pe.withStroke(linewidth=3, foreground=PAGE_BG)],
    )

# Vertex dots: every point where two or more propagators meet
ends = pd.concat([df[[X0, Y0]].set_axis(["x", "y"], axis=1), df[[X1, Y1]].set_axis(["x", "y"], axis=1)])
meets = ends.groupby(["x", "y"]).size()
vx, vy = zip(*meets[meets >= 2].index, strict=True)
ax.plot(vx, vy, "o", color=INK, markersize=9, zorder=5)

# Time arrow, left to right, between the two loops
ax.add_patch(
    FancyArrowPatch((5.8, 1.8), (10.2, 1.8), arrowstyle="-|>", color=INK_MUTED, mutation_scale=14, lw=1.4, zorder=1)
)
ax.text(8.0, 1.45, "time", fontsize=10, ha="center", va="top", color=INK_MUTED, fontstyle="italic")

KEY_Y = 0.45
# Key: one sample per line type in the diagram, drawn with the same routine as the propagators
kinds = list(dict.fromkeys(df[KIND]))
names = [STYLES[k]["key"] for k in kinds] + ["Vertex"]
gaps = [1.9 + 0.12 * len(n) for n in names]  # sample, text and spacing, widened by the text length
kx = (16.0 - sum(gaps) + 0.6) / 2
for i, name in enumerate(names):
    if i < len(kinds):
        draw_line(kinds[i], kx, KEY_Y, kx + 1.2, KEY_Y)
    else:
        ax.plot(kx + 0.6, KEY_Y, "o", color=INK, markersize=7)
    ax.text(kx + 1.5, KEY_Y, name, fontsize=8, va="center", color=INK_SOFT)
    kx += gaps[i]

ax.set_title("feynman-basic · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", pad=2, color=INK)
fig.subplots_adjust(left=0.01, right=0.99, top=0.95, bottom=0.01)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
