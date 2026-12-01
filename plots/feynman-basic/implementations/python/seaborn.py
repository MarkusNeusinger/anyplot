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
FERMION = "#009E73"  # Imprint position 1 (brand green) — electrons
PHOTON = "#C475FD"  # Imprint position 2 (lavender)    — photons
GLUON = "#4467A3"  # Imprint position 3 (blue)         — gluons
SCALAR = "#BD8233"  # Imprint position 4 (ochre)        — scalar boson (Higgs)

IMPRINT_PALETTE = [FERMION, PHOTON, GLUON, SCALAR, "#AE3030", "#2ABCCD", "#954477", "#99B314"]
sns.set_theme(style="white", rc={"figure.facecolor": PAGE_BG, "axes.facecolor": PAGE_BG, "text.color": INK})
sns.set_palette(IMPRINT_PALETTE)

# Constants
STYLE = {
    "fermion": {"color": FERMION, "name": "Fermion\n(solid + arrow)"},
    "photon": {"color": PHOTON, "name": "Photon\n(wavy)"},
    "gluon": {"color": GLUON, "name": "Gluon\n(curly)"},
    "scalar": {"color": SCALAR, "name": "Scalar Boson\n(dashed)"},
}


def line_path(p0, p1, kind, n=600):
    """Points of a propagator from p0 to p1: straight, wavy (photon) or looped (gluon)."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    d = p1 - p0
    length = np.linalg.norm(d)
    u, nrm = d / length, np.array([-d[1], d[0]]) / length
    t = np.linspace(0, 1, n)
    cycles = max(2, round(length / 0.75))
    phase = 2 * np.pi * cycles * t
    along, side = t * length, np.zeros(n)
    if kind == "photon":
        side = 0.26 * np.sin(phase)
    elif kind == "gluon":
        along = t * length - 0.30 * np.sin(phase)
        side = 0.30 * (1 - np.cos(phase)) - 0.30
    pts = p0 + np.outer(along, u) + np.outer(side, nrm)
    return pd.DataFrame({"x": pts[:, 0], "y": pts[:, 1]})


# Data: schematic geometry of gluon fusion gg -> H -> gamma gamma (positions are laid out, not measured)
# Left top-quark triangle A, B, C; Higgs line C -> D; right top-quark triangle D, E, F
points = {
    "g1": (1.2, 7.0),
    "g2": (1.2, 0.8),
    "A": (4.6, 5.7),
    "B": (4.6, 2.1),
    "C": (7.3, 3.9),
    "D": (10.7, 3.9),
    "E": (13.4, 5.7),
    "F": (13.4, 2.1),
    "y1": (16.8, 7.0),
    "y2": (16.8, 0.8),
}
# (from, to, particle type, label); the quark arrows run around each loop in one direction
propagators = [
    ("g1", "A", "gluon", "$g$"),
    ("g2", "B", "gluon", "$g$"),
    ("A", "C", "fermion", "$t$"),
    ("C", "B", "fermion", "$t$"),
    ("B", "A", "fermion", "$t$"),
    ("C", "D", "scalar", "$H$"),
    ("D", "E", "fermion", "$t$"),
    ("E", "F", "fermion", "$t$"),
    ("F", "D", "fermion", "$t$"),
    ("E", "y1", "photon", r"$\gamma$"),
    ("F", "y2", "photon", r"$\gamma$"),
]
vertex_names = ["A", "B", "C", "D", "E", "F"]

# Plot: reads only the geometry above
# Canvas — landscape 3200 × 1800 px
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

loop_centers = {name: np.mean([points[v] for v in vs], axis=0) for name, vs in {"left": "ABC", "right": "DEF"}.items()}
label_kw = {"fontsize": 10, "fontweight": "bold", "ha": "center", "va": "center"}

for src, dst, kind, label in propagators:
    p0, p1 = np.array(points[src]), np.array(points[dst])
    color = STYLE[kind]["color"]
    if kind == "scalar":
        path = pd.DataFrame({"x": [p0[0], p1[0]], "y": [p0[1], p1[1]]})
        sns.lineplot(
            data=path, x="x", y="y", ax=ax, color=color, linewidth=2.5, linestyle="--", legend=False, estimator=None
        )
    else:
        sns.lineplot(
            data=line_path(p0, p1, kind),
            x="x",
            y="y",
            ax=ax,
            color=color,
            linewidth=2.5,
            sort=False,
            legend=False,
            estimator=None,
        )
    mid, step = (p0 + p1) / 2, (p1 - p0) / np.linalg.norm(p1 - p0)
    if kind == "fermion":  # arrowhead at the middle of the line, pointing along the flow
        ax.annotate(
            "",
            xy=mid + 0.12 * step,
            xytext=mid - 0.12 * step,
            arrowprops={
                "arrowstyle": "-|>",
                "color": color,
                "lw": 2.5,
                "mutation_scale": 18,
                "shrinkA": 0,
                "shrinkB": 0,
            },
        )
        centre = loop_centers["left" if src in "ABC" else "right"]
        away = mid - centre
        pos = mid + 0.75 * away / np.linalg.norm(away)
    elif kind == "scalar":
        pos = mid + np.array([0, 0.6])
    elif src in points and dst.startswith("y"):
        pos = p1 + np.array([0.6, 0.35 if p1[1] > 3 else -0.35])
    else:
        pos = p0 + np.array([-0.6, 0.4 if p0[1] > 3 else -0.4])
    ax.text(pos[0], pos[1], label, color=color, **label_kw)

# Interaction vertex dots
vertex_df = pd.DataFrame([points[v] for v in vertex_names], columns=["x", "y"])
sns.scatterplot(
    data=vertex_df, x="x", y="y", ax=ax, color=FERMION, s=100, zorder=5, legend=False, edgecolor=PAGE_BG, linewidth=1.2
)

# Time arrow
ax.annotate(
    "",
    xy=(13.0, -0.5),
    xytext=(5.0, -0.5),
    arrowprops={"arrowstyle": "-|>", "color": INK_MUTED, "lw": 1.5, "mutation_scale": 12},
)
ax.text(9.0, -0.95, "time", fontsize=8, color=INK_MUTED, ha="center", style="italic")

# Separator between main diagram and reference legend
ax.plot([0.5, 17.5], [-1.45, -1.45], color=INK_SOFT, lw=0.5, alpha=0.4)

# Elevated card background for the line-style key
legend_card = mpatches.FancyBboxPatch(
    (0.0, -3.6),
    18.0,
    2.05,
    boxstyle="round,pad=0.0",
    facecolor=ELEVATED_BG,
    edgecolor=INK_SOFT,
    linewidth=0.5,
    transform=ax.transData,
    zorder=0.5,
)
ax.add_patch(legend_card)

# Key: one glyph per line style
key_y = -2.3
key_spans = [(1.0, 3.8), (5.6, 8.4), (10.2, 13.0), (14.4, 17.2)]
for (x0, x1), (kind, style) in zip(key_spans, STYLE.items(), strict=True):
    color = style["color"]
    if kind == "fermion":
        ax.annotate(
            "",
            xy=(x1, key_y),
            xytext=(x0, key_y),
            arrowprops={"arrowstyle": "-|>", "color": color, "lw": 2.5, "mutation_scale": 15},
        )
    elif kind == "scalar":
        glyph = pd.DataFrame({"x": [x0, x1], "y": [key_y, key_y]})
        sns.lineplot(
            data=glyph, x="x", y="y", ax=ax, color=color, linewidth=2.5, linestyle="--", legend=False, estimator=None
        )
    else:
        sns.lineplot(
            data=line_path((x0, key_y), (x1, key_y), kind),
            x="x",
            y="y",
            ax=ax,
            color=color,
            linewidth=2.5,
            sort=False,
            legend=False,
            estimator=None,
        )
    ax.text(
        (x0 + x1) / 2, key_y - 0.35, style["name"], fontsize=8, ha="center", va="top", color=color, fontweight="bold"
    )

# Title
title = "Gluon Fusion to Higgs · feynman-basic · python · seaborn · anyplot.ai"
ax.set_title(title, fontsize=12, fontweight="medium", color=INK, pad=12)
ax.set_xlim(-2.0, 20.0)
ax.set_ylim(-3.7, 7.6)
ax.set_aspect("equal", adjustable="box")
ax.axis("off")
sns.despine(ax=ax, left=True, bottom=True)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
