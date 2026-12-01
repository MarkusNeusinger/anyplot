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
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
sns.set_theme(style="white", rc={"figure.facecolor": PAGE_BG, "axes.facecolor": PAGE_BG, "text.color": INK})
sns.set_palette(IMPRINT_PALETTE)

# Constants: per particle type a color, a key text, a line style and the half length of its arrow (none = no arrow)
DASHED = (0, (3.2, 2.0))
KIND_STYLE = {
    "fermion": (IMPRINT_PALETTE[0], "Fermion\n(solid + arrow)", "-", [0.12]),
    "photon": (IMPRINT_PALETTE[1], "Photon\n(wavy)", "-", []),
    "gluon": (IMPRINT_PALETTE[2], "Gluon\n(curly)", "-", []),
    "boson": (IMPRINT_PALETTE[3], "Scalar boson\n(dashed)", DASHED, []),
}

# Column names
KIND = "kind"  # role: particles
LABEL = "label"  # role: particles
X0, Y0, X1, Y1 = "x0", "y0", "x1", "y1"  # role: propagators
LX, LY = "label_x", "label_y"  # role: propagators


def line_xy(kind, p0, p1):
    """Points of one propagator: straight, sinusoidal (photon) or looped (gluon)."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    length = np.linalg.norm(p1 - p0)
    u = (p1 - p0) / length
    n = np.array([-u[1], u[0]])
    t = np.linspace(0, 1, 600)
    if kind == "photon":
        waves = round(length / 0.55)
        along, across = t * length, 0.17 * np.sin(2 * np.pi * waves * t)
    elif kind == "gluon":
        coils = round(length / 0.62)
        loop = 1.7 * length / (2 * np.pi * coils)
        phase = 2 * np.pi * coils * t
        along, across = t * length + loop * np.sin(phase), loop * (1 - np.cos(phase))
    else:
        along, across = t * length, 0 * t
    return p0[0] + np.outer(along, u)[:, 0] + across * n[0], p0[1] + np.outer(along, u)[:, 1] + across * n[1]


# Data: gg → H → γγ — two gluons enter a top-quark triangle, a Higgs crosses to a
# second triangle, two photons leave. Positions are schematic, time runs left to right.
A, B, C = (4.4, 4.4), (4.4, 1.6), (6.8, 3.0)  # first top-quark loop
C2, D, E = (9.2, 3.0), (11.6, 4.4), (11.6, 1.6)  # second top-quark loop
df = pd.DataFrame(
    [
        ("gluon", (0.4, 5.8), A, r"$g$", (-0.2, 5.8)),
        ("gluon", (0.4, 0.2), B, r"$g$", (-0.2, 0.2)),
        ("fermion", A, C, r"$t$", (6.1, 4.1)),
        ("fermion", C, B, r"$t$", (6.1, 1.9)),
        ("fermion", B, A, r"$t$", (3.9, 3.0)),
        ("boson", C, C2, r"$H$", (8.0, 3.5)),
        ("fermion", C2, D, r"$t$", (9.9, 4.1)),
        ("fermion", D, E, r"$t$", (12.1, 3.0)),
        ("fermion", E, C2, r"$t$", (9.9, 1.9)),
        ("photon", D, (15.6, 5.8), r"$\gamma$", (15.9, 5.8)),
        ("photon", E, (15.6, 0.2), r"$\gamma$", (15.9, 0.2)),
    ],
    columns=[KIND, "start", "end", LABEL, "label_xy"],
)
df[[X0, Y0]] = pd.DataFrame(df["start"].tolist())
df[[X1, Y1]] = pd.DataFrame(df["end"].tolist())
df[[LX, LY]] = pd.DataFrame(df["label_xy"].tolist())
df = df.drop(columns=["start", "end", "label_xy"])

# Plot: reads only df and the constants above
# Canvas — landscape 3200 × 1800 px
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

for _, row in df.iterrows():
    color, _, linestyle, arrows = KIND_STYLE[row[KIND]]
    p0, p1 = np.array([row[X0], row[Y0]]), np.array([row[X1], row[Y1]])
    x, y = line_xy(row[KIND], p0, p1)
    sns.lineplot(
        data=pd.DataFrame({"x": x, "y": y}),
        x="x",
        y="y",
        ax=ax,
        color=color,
        linewidth=2.5,
        sort=False,
        estimator=None,
        linestyle=linestyle,
        legend=False,
    )
    mid, step = (p0 + p1) / 2, (p1 - p0) / np.linalg.norm(p1 - p0)
    for half in arrows:  # fermion arrow at the middle of the line, along the flow
        ax.annotate(
            "",
            xy=mid + half * step,
            xytext=mid - half * step,
            arrowprops={
                "arrowstyle": "-|>",
                "color": color,
                "lw": 2.5,
                "mutation_scale": 18,
                "shrinkA": 0,
                "shrinkB": 0,
            },
        )
    ax.text(row[LX], row[LY], row[LABEL], fontsize=11, ha="center", va="center", color=color)

# Interaction vertices: every point where at least two lines meet
ends = pd.concat([df[[X0, Y0]].set_axis(["x", "y"], axis=1), df[[X1, Y1]].set_axis(["x", "y"], axis=1)])
vertex_df = ends.value_counts().rename("lines").reset_index()
vertex_df = vertex_df[vertex_df["lines"] >= 2]
sns.scatterplot(
    data=vertex_df,
    x="x",
    y="y",
    ax=ax,
    color=IMPRINT_PALETTE[0],
    s=110,
    edgecolor=PAGE_BG,
    linewidth=1.2,
    zorder=5,
    legend=False,
)

# Time arrow
ax.annotate(
    "",
    xy=(12.5, -0.45),
    xytext=(3.5, -0.45),
    arrowprops={"arrowstyle": "-|>", "color": INK_MUTED, "lw": 1.5, "mutation_scale": 12},
)
ax.text(12.9, -0.45, "time", fontsize=8, color=INK_MUTED, ha="left", va="center", style="italic")

# Line-style key on an elevated card
ax.add_patch(
    mpatches.FancyBboxPatch(
        (-0.7, -2.65),
        17.4,
        1.65,
        boxstyle="round,pad=0.0",
        facecolor=ELEVATED_BG,
        edgecolor=INK_SOFT,
        linewidth=0.5,
        zorder=0.5,
    )
)
key_y = -1.55
for i, (kind, (color, name, linestyle, arrows)) in enumerate(KIND_STYLE.items()):
    cx = 8 + 4.4 * (i - 1.5)
    x, y = line_xy(kind, (cx - 0.9, key_y), (cx + 0.9, key_y))
    sns.lineplot(
        data=pd.DataFrame({"x": x, "y": y}),
        x="x",
        y="y",
        ax=ax,
        color=color,
        linewidth=2.5,
        sort=False,
        estimator=None,
        linestyle=linestyle,
    )
    for half in arrows:
        ax.annotate(
            "",
            xy=(cx + half, key_y),
            xytext=(cx - half, key_y),
            arrowprops={
                "arrowstyle": "-|>",
                "color": color,
                "lw": 2.5,
                "mutation_scale": 15,
                "shrinkA": 0,
                "shrinkB": 0,
            },
        )
    ax.text(cx, key_y - 0.3, name, fontsize=8, ha="center", va="top", color=color, fontweight="bold")

# Title
title = "Gluon Fusion to Higgs · feynman-basic · python · seaborn · anyplot.ai"
ax.set_title(title, fontsize=11.5, fontweight="medium", color=INK, pad=10)
ax.set_xlim(-1.2, 17.2)
ax.set_ylim(-2.8, 6.4)
ax.set_aspect("equal", adjustable="datalim")
ax.axis("off")

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
