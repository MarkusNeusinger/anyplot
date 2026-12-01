"""anyplot.ai
feynman-basic: Feynman Diagram for Particle Interactions
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

import os
import sys


# Remove this directory from sys.path to prevent local matplotlib.py from
# shadowing the installed package (implementations dir contains other lib files)
_here = os.path.realpath(os.path.dirname(os.path.abspath(__file__)))
sys.path = [p for p in sys.path if os.path.realpath(p if p else os.getcwd()) != _here]

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — canonical order, first series always #009E73
FERMION = "#009E73"  # Imprint position 1 (brand green) — top quarks
PHOTON = "#C475FD"  # Imprint position 2 (lavender)    — photons
GLUON = "#4467A3"  # Imprint position 3 (blue)         — gluons
SCALAR = "#BD8233"  # Imprint position 4 (ochre)        — Higgs boson
IMPRINT_PALETTE = [FERMION, PHOTON, GLUON, SCALAR, "#AE3030", "#2ABCCD", "#954477", "#99B314"]
LINE_COLORS = {"fermion": FERMION, "photon": PHOTON, "gluon": GLUON, "scalar": SCALAR}
sns.set_theme(style="white", rc={"figure.facecolor": PAGE_BG, "axes.facecolor": PAGE_BG, "text.color": INK})
sns.set_palette(IMPRINT_PALETTE)

# Data: the diagram's schematic geometry — gluon fusion gg -> H -> gamma gamma.
# Two gluons enter a top-quark triangle (v1, v2, v3), a Higgs leaves v3 for a second
# top-quark triangle (v4, v5, v6), and two photons leave it. Both fermion loops run
# clockwise, so every arrow follows the one before it through each vertex.
points = {
    "g_top": (0.12, 0.95),
    "g_bot": (0.12, 0.29),
    "v1": (0.50, 0.82),
    "v2": (0.50, 0.42),
    "v3": (0.80, 0.62),
    "v4": (1.10, 0.62),
    "v5": (1.40, 0.82),
    "v6": (1.40, 0.42),
    "a_top": (1.78, 0.95),
    "a_bot": (1.78, 0.29),
}
# (kind, start, end, label, side of the coil); the key rows repeat each style on its own short segment
propagators = [
    ("gluon", "g_top", "v1", "g", -1),
    ("gluon", "g_bot", "v2", "g", 1),
    ("fermion", "v1", "v3", "t", 0),
    ("fermion", "v3", "v2", "t", 0),
    ("fermion", "v2", "v1", "t", 0),
    ("scalar", "v3", "v4", "H", 0),
    ("fermion", "v4", "v5", "t", 0),
    ("fermion", "v5", "v6", "t", 0),
    ("fermion", "v6", "v4", "t", 0),
    ("photon", "v5", "a_top", "γ", 0),
    ("photon", "v6", "a_bot", "γ", 0),
]
KEY_Y = -0.08
key_rows = [
    ("fermion", "Fermion\n(solid + arrow)", 0.19),
    ("photon", "Photon\n(wavy)", 0.62),
    ("gluon", "Gluon\n(curly)", 1.09),
    ("scalar", "Scalar boson\n(dashed)", 1.56),
]
KEY_HALF = 0.14

# Plot: reads only the geometry above
# Canvas — landscape 3200 × 1800 px, equal aspect so coils and waves keep their shape
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

segments = [(kind, np.array(points[a]), np.array(points[b]), side) for kind, a, b, _, side in propagators]
segments += [(kind, np.array([x - KEY_HALF, KEY_Y]), np.array([x + KEY_HALF, KEY_Y]), 1) for kind, _, x in key_rows]

t = np.linspace(0, 1, 800)
for kind, start, end, side in segments:
    direction = end - start
    length = np.linalg.norm(direction)
    normal = np.array([-direction[1], direction[0]]) / length
    offset = np.zeros_like(t)
    along = np.zeros_like(t)
    if kind == "photon":
        offset = 0.025 * np.sin(2 * np.pi * round(length / 0.1) * t)
    elif kind == "gluon":
        n_coils = round(length / 0.075)
        radius = length / (2 * np.pi * n_coils) * 4.0
        phase = 2 * np.pi * n_coils * t
        along = radius * np.sin(phase) / length
        offset = side * radius * (1 - np.cos(phase))
    curve = pd.DataFrame(
        {
            "x": start[0] + (t + along) * direction[0] + offset * normal[0],
            "y": start[1] + (t + along) * direction[1] + offset * normal[1],
        }
    )
    line_kw = {"linestyle": (0, (4, 2.5))} if kind == "scalar" else {}
    sns.lineplot(
        data=curve,
        x="x",
        y="y",
        ax=ax,
        color=LINE_COLORS[kind],
        linewidth=2.5,
        sort=False,
        estimator=None,
        legend=False,
        **line_kw,
    )
    if kind == "fermion":
        # arrowhead at the middle of the line, pointing along the particle flow
        mid = start + 0.5 * direction
        tip = direction / length * 0.012
        ax.annotate(
            "",
            xy=mid + tip,
            xytext=mid - tip,
            arrowprops={
                "arrowstyle": "-|>",
                "color": FERMION,
                "lw": 2.5,
                "mutation_scale": 18,
                "shrinkA": 0,
                "shrinkB": 0,
            },
        )

# Interaction vertex dots
vertex_df = pd.DataFrame([points[v] for v in points if v.startswith("v")], columns=["x", "y"])
sns.scatterplot(data=vertex_df, x="x", y="y", ax=ax, color=INK, edgecolor=PAGE_BG, s=110, zorder=5, legend=False)

# Propagator labels: outside each triangle, beyond the end of each external leg
loops = [vertex_df.iloc[:3].mean().to_numpy(), vertex_df.iloc[3:].mean().to_numpy()]
for kind, a, b, label, _ in propagators:
    start, end = np.array(points[a]), np.array(points[b])
    mid = (start + end) / 2
    if kind == "fermion":
        loop = loops[0] if a in ("v1", "v2", "v3") else loops[1]
        push = (mid - loop) / np.linalg.norm(mid - loop) * 0.075
        label_xy = mid + push
        label = "t"
    elif kind == "scalar":
        label_xy = mid + np.array([0, 0.065])
    else:
        far = start if a.startswith(("g", "a")) else end
        away = (start - end) if a.startswith(("g", "a")) else (end - start)
        label_xy = far + away / np.linalg.norm(away) * 0.07
    ax.text(
        *label_xy,
        f"${label}$" if label.isascii() else f"${'\\gamma'}$",
        fontsize=10,
        fontweight="bold",
        ha="center",
        va="center",
        color=LINE_COLORS[kind],
    )

# Time arrow
time_y = 0.17
ax.annotate(
    "",
    xy=(1.40, time_y),
    xytext=(0.50, time_y),
    arrowprops={"arrowstyle": "-|>", "color": INK_MUTED, "lw": 1.5, "mutation_scale": 12},
)
ax.text(0.95, time_y - 0.045, "time", fontsize=8, color=INK_MUTED, ha="center", va="top", style="italic")

# Key card: one short sample of each line style
card = mpatches.FancyBboxPatch(
    (0.0, KEY_Y - 0.17),
    1.78 + 0.0,
    0.30,
    boxstyle="round,pad=0.0",
    facecolor=ELEVATED_BG,
    edgecolor=INK_SOFT,
    linewidth=0.5,
    zorder=0.5,
)
ax.add_patch(card)
for kind, name, x in key_rows:
    ax.text(x, KEY_Y - 0.045, name, fontsize=8, ha="center", va="top", color=LINE_COLORS[kind], fontweight="bold")

title = "gg → H → γγ · feynman-basic · python · seaborn · anyplot.ai"
ax.set_title(title, fontsize=12, fontweight="medium", color=INK, pad=8)
ax.set_aspect("equal")
ax.set_xlim(-0.05, 1.83)
ax.set_ylim(-0.26, 1.02)
ax.axis("off")
sns.despine(ax=ax, left=True, bottom=True)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
