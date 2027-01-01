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
SCALAR = "#BD8233"  # Imprint position 4 (ochre)        — scalar bosons

IMPRINT_PALETTE = [FERMION, PHOTON, GLUON, SCALAR, "#AE3030", "#2ABCCD", "#954477", "#99B314"]
sns.set_theme(style="white", rc={"figure.facecolor": PAGE_BG, "axes.facecolor": PAGE_BG, "text.color": INK})
sns.set_palette(IMPRINT_PALETTE)

# Constants: the four particle line types of the plot type, each with its Imprint color
FERMION_TYPE, PHOTON_TYPE, GLUON_TYPE, SCALAR_TYPE = "fermion", "photon", "gluon", "scalar"
LINE_COLOR = {FERMION_TYPE: FERMION, PHOTON_TYPE: PHOTON, GLUON_TYPE: GLUON, SCALAR_TYPE: SCALAR}

# Columns: one row per propagator, drawn from (X0, Y0) to (X1, Y1)
TYPE = "Particle type"  # role: particles
LABEL = "Particle label"  # role: extra
X0 = "Start x"  # role: propagators
Y0 = "Start y"  # role: extra
X1 = "End x"  # role: extra
Y1 = "End y"  # role: extra
LX = "Label x"  # role: extra
LY = "Label y"  # role: extra

# Data: Higgs decay H -> b bbar with a gluon radiated off the b and a photon off the bbar.
# The fermion line runs bbar(out) -> v3 -> v1 -> v2 -> b(out), so its arrows are unbroken.
# Vertices: v1 = (0.28, 0.60) H decay, v2 = (0.52, 0.78) gluon emission, v3 = (0.52, 0.42) photon emission
rows = [
    (SCALAR_TYPE, r"$H$", 0.05, 0.60, 0.28, 0.60, 0.165, 0.66),
    (FERMION_TYPE, r"$\bar{b}$", 0.95, 0.24, 0.52, 0.42, 0.99, 0.24),
    (FERMION_TYPE, r"$\bar{b}$", 0.52, 0.42, 0.28, 0.60, 0.373, 0.474),
    (FERMION_TYPE, r"$b$", 0.28, 0.60, 0.52, 0.78, 0.373, 0.726),
    (FERMION_TYPE, r"$b$", 0.52, 0.78, 0.95, 0.96, 0.99, 0.96),
    (GLUON_TYPE, r"$g$", 0.52, 0.78, 0.95, 0.70, 0.99, 0.70),
    (PHOTON_TYPE, r"$\gamma$", 0.52, 0.42, 0.95, 0.50, 0.99, 0.50),
]
df = pd.DataFrame(rows, columns=[TYPE, LABEL, X0, Y0, X1, Y1, LX, LY])

# Plot
# Canvas — landscape 3200 × 1800 px
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

t = np.linspace(0, 1, 1000)

for _, r in df.iterrows():
    start = np.array([r[X0], r[Y0]])
    delta = np.array([r[X1], r[Y1]]) - start
    length = np.linalg.norm(delta)
    along = delta / length
    side = np.array([-along[1], along[0]])
    color = LINE_COLOR[r[TYPE]]
    if r[TYPE] == PHOTON_TYPE:
        # sinusoid around the straight axis; zero at both ends, so it meets its vertex exactly
        wave = 0.018 * np.sin(2 * np.pi * 6 * t)
        xy = start + np.outer(t * length, along) + np.outer(wave, side)
    elif r[TYPE] == GLUON_TYPE:
        # cycloid coils that bulge away from the b line; zero offset at both ends
        n_coils = 6
        r_coil = length / (2 * np.pi * n_coils) * 2.0
        phase = 2 * np.pi * n_coils * t
        away = -side if delta[1] < 0 else side
        xy = start + np.outer(t * length + r_coil * np.sin(phase), along) + np.outer(r_coil * (1 - np.cos(phase)), away)
    else:
        xy = start + np.outer(t * length, along)
    line_df = pd.DataFrame({"x": xy[:, 0], "y": xy[:, 1]})
    dashes = {"linestyle": "--"} if r[TYPE] == SCALAR_TYPE else {}
    sns.lineplot(data=line_df, x="x", y="y", ax=ax, color=color, linewidth=2.5, sort=False, legend=False, **dashes)
    if r[TYPE] == FERMION_TYPE:
        # arrowhead at the middle of the segment, pointing along the flow of the fermion line
        mid = start + delta / 2
        ax.annotate(
            "",
            xy=mid + along * 0.01,
            xytext=mid - along * 0.01,
            arrowprops={
                "arrowstyle": "-|>",
                "color": color,
                "lw": 2.5,
                "mutation_scale": 18,
                "shrinkA": 0,
                "shrinkB": 0,
            },
        )
    ax.text(r[LX], r[LY], r[LABEL], fontsize=10, fontweight="bold", ha="center", va="center", color=color, zorder=6)

# Interaction vertex dots where the propagators meet
vertex_df = pd.DataFrame(
    pd.concat([df[[X0, Y0]].set_axis(["x", "y"], axis=1), df[[X1, Y1]].set_axis(["x", "y"], axis=1)]).value_counts()
).reset_index()
vertex_df = vertex_df[vertex_df["count"] > 1]
sns.scatterplot(data=vertex_df, x="x", y="y", ax=ax, color=FERMION, s=100, zorder=5, legend=False)

# Time arrow
ax.annotate(
    "",
    xy=(0.90, 0.12),
    xytext=(0.10, 0.12),
    arrowprops={"arrowstyle": "-|>", "color": INK_MUTED, "lw": 1.5, "mutation_scale": 12},
)
ax.text(0.50, 0.08, "time", fontsize=8, color=INK_MUTED, ha="center", style="italic")

# Separator between main diagram and reference legend
ax.plot([0.03, 0.97], [0.03, 0.03], color=INK_SOFT, lw=0.5, alpha=0.4)

# Elevated card background for reference legend (visual separation)
legend_card = mpatches.FancyBboxPatch(
    (0.01, -0.21),
    0.98,
    0.23,
    boxstyle="round,pad=0.0",
    facecolor=ELEVATED_BG,
    edgecolor=INK_SOFT,
    linewidth=0.5,
    alpha=1.0,
    transform=ax.transData,
    zorder=0.5,
)
ax.add_patch(legend_card)

# === Reference legend: all 4 particle line styles ===
ref_y = -0.07
ref_spans = [(0.05, 0.18), (0.30, 0.43), (0.55, 0.68), (0.80, 0.93)]
ref_names = ["Fermion\n(solid + arrow)", "Photon\n(wavy)", "Gluon\n(curly)", "Scalar Boson\n(dashed)"]
ref_cols = [FERMION, PHOTON, GLUON, SCALAR]

# Fermion reference
ax.annotate(
    "",
    xy=(ref_spans[0][1], ref_y),
    xytext=(ref_spans[0][0], ref_y),
    arrowprops={"arrowstyle": "-|>", "color": FERMION, "lw": 2.5, "mutation_scale": 15},
)

# Photon reference — wavy
tr = np.linspace(0, 1, 300)
xs0, xs1 = ref_spans[1]
photon_ref = pd.DataFrame({"x": xs0 + tr * (xs1 - xs0), "y": ref_y + 0.018 * np.sin(2 * np.pi * 4 * tr)})
sns.lineplot(data=photon_ref, x="x", y="y", ax=ax, color=PHOTON, linewidth=2.5, sort=False, legend=False)

# Gluon reference — curly (cycloid parameterization)
tg = np.linspace(0, 1, 1000)
xs0, xs1 = ref_spans[2]
span_g = xs1 - xs0
n_coils = 4
r_coil = span_g / (2 * np.pi * n_coils) * 4.0
phase_g = 2 * np.pi * n_coils * tg
gluon_ref = pd.DataFrame(
    {"x": xs0 + tg * span_g + r_coil * np.sin(phase_g), "y": ref_y + r_coil * (1 - np.cos(phase_g))}
)
sns.lineplot(data=gluon_ref, x="x", y="y", ax=ax, color=GLUON, linewidth=2.5, sort=False, legend=False)

# Scalar boson reference — dashed
xs0, xs1 = ref_spans[3]
boson_ref = pd.DataFrame({"x": [xs0, xs1], "y": [ref_y, ref_y]})
sns.lineplot(data=boson_ref, x="x", y="y", ax=ax, color=SCALAR, linewidth=2.5, linestyle="--", legend=False)

# Reference labels below each style
for (xs0, xs1), name, col in zip(ref_spans, ref_names, ref_cols, strict=False):
    ax.text((xs0 + xs1) / 2, ref_y - 0.05, name, fontsize=8, ha="center", va="top", color=col, fontweight="bold")

# Title
title = "Higgs Decay · feynman-basic · python · seaborn · anyplot.ai"
ax.set_title(title, fontsize=12, fontweight="medium", color=INK, pad=12)
ax.set_xlim(-0.05, 1.05)
ax.set_ylim(-0.24, 1.02)
ax.axis("off")
sns.despine(ax=ax, left=True, bottom=True)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
