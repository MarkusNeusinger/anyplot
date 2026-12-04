"""anyplot.ai
line-tanabe-sugano: Tanabe-Sugano Diagram for Crystal Field Theory
Library: seaborn 0.13.2 | Python 3.13.15
Quality: pending | Created: 2026-10-01
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: spin-allowed is position 1 (brand green), spin-forbidden position 2
IMPRINT = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
C_OVER_B = 4.633  # Racah ratio C/B for Co2+ (Tanabe & Sugano, J. Phys. Soc. Jpn. 9, 753 (1954))
ENERGY_LIMIT = 78  # top of the plotted E/B range; roots that rise past it are cut off there
FIELD_MAX = 30  # right edge of the plotted Delta_o/B range
LABEL_GAP = 2.6  # minimum E/B distance between neighbouring term labels

# Column names
DELTA = "Ligand-field strength Δo/B"  # role: delta_over_b
ENERGY = "Term energy above ground term E/B"  # role: energy_over_b
TERM = "term"  # role: term
SPIN = "spin_class"  # role: spin_allowed
ALLOWED = "spin-allowed (quartet)"
FORBIDDEN = "spin-forbidden (doublet)"

# Data: d7 (Co2+) in an octahedral field. The Tanabe-Sugano matrices in the strong-field
# basis, in units of B with Dq/B on the diagonal; every root of every block is a term.
delta_over_b = np.linspace(0, FIELD_MAX, 301)
dq = delta_over_b / 10  # Delta_o = 10 Dq
sqrt2, sqrt3 = np.sqrt(2), np.sqrt(3)

ts_blocks = {
    "4T1": ([2 * dq - 3, -8 * dq - 12], {(0, 1): 6}),
    "4T2": ([2 * dq - 15], {}),
    "4A2": ([12 * dq - 15], {}),
    "2A1": ([2 * dq - 11 + 3 * C_OVER_B], {}),
    "2A2": ([2 * dq + 9 + 3 * C_OVER_B], {}),
    "2E": (
        [12 * dq - 6 + 3 * C_OVER_B, 2 * dq + 8 + 6 * C_OVER_B, 2 * dq - 1 + 3 * C_OVER_B, -18 * dq - 8 + 4 * C_OVER_B],
        {(0, 1): -6 * sqrt2, (0, 2): -3 * sqrt2, (1, 2): 10, (1, 3): sqrt3 * (2 + C_OVER_B), (2, 3): 2 * sqrt3},
    ),
    "2T1": (
        [
            12 * dq - 6 + 3 * C_OVER_B,
            2 * dq + 3 * C_OVER_B,
            2 * dq - 6 + 3 * C_OVER_B,
            -8 * dq - 6 + 3 * C_OVER_B,
            -8 * dq - 2 + 3 * C_OVER_B,
        ],
        {
            (0, 1): -3,
            (0, 2): 3,
            (0, 4): -2 * sqrt3,
            (1, 2): -3,
            (1, 3): 3,
            (1, 4): 3 * sqrt3,
            (2, 3): -3,
            (2, 4): -sqrt3,
            (3, 4): 2 * sqrt3,
        },
    ),
    "2T2": (
        [
            12 * dq + 5 * C_OVER_B,
            2 * dq - 6 + 3 * C_OVER_B,
            2 * dq + 4 + 3 * C_OVER_B,
            -8 * dq + 6 + 5 * C_OVER_B,
            -8 * dq - 2 + 3 * C_OVER_B,
        ],
        {
            (0, 1): -3 * sqrt3,
            (0, 2): -5 * sqrt3,
            (0, 3): 4 + 2 * C_OVER_B,
            (0, 4): 2,
            (1, 2): 3,
            (1, 3): -3 * sqrt3,
            (1, 4): -3 * sqrt3,
            (2, 3): -sqrt3,
            (2, 4): sqrt3,
            (3, 4): 10,
        },
    ),
}

# Diagonalize every symmetry block at each field strength (roots come out ascending,
# so terms of the same symmetry and spin only ever approach, never cross)
block_roots = {}
for block, (diagonal, off_diagonal) in ts_blocks.items():
    size = len(diagonal)
    matrices = np.zeros((delta_over_b.size, size, size))
    for i, element in enumerate(diagonal):
        matrices[:, i, i] = element
    for (i, j), element in off_diagonal.items():
        matrices[:, i, j] = matrices[:, j, i] = element
    block_roots[block] = np.linalg.eigvalsh(matrices)

# Energies are measured from the ground term, which switches from the high-spin
# 4T1g to the low-spin 2Eg at the crossover and kinks every curve there
ground_energy = np.min([roots[:, 0] for roots in block_roots.values()], axis=0)

# One curve per root. A block with several roots (an avoided crossing keeps both curves)
# names them by parent term for the quartet and by root number for the doublets.
parent_terms = {("4T1", 0): "(F)", ("4T1", 1): "(P)"}
curves = []
for block, roots in block_roots.items():
    symbol = rf"$^{{{block[0]}}}{block[1]}_{{{block[2:]}g}}$"
    for root in range(roots.shape[1]):
        suffix = parent_terms.get((block, root), f" ({root + 1})" if root and block[0] == "2" else "")
        curves.append(
            pd.DataFrame(
                {
                    DELTA: delta_over_b,
                    ENERGY: roots[:, root] - ground_energy,
                    TERM: symbol + suffix,
                    SPIN: ALLOWED if block[0] == "4" else FORBIDDEN,
                }
            )
        )
df = pd.concat(curves, ignore_index=True)
crossover = np.interp(0.0, block_roots["4T1"][:, 0] - block_roots["2E"][:, 0], delta_over_b)

# Plot
spin_classes = [ALLOWED, FORBIDDEN]
spin_colors = dict(zip(spin_classes, IMPRINT, strict=False))
sns.set_theme(
    style="ticks",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.edgecolor": INK_SOFT,
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": INK_SOFT,
        "ytick.color": INK_SOFT,
        "grid.color": INK,
        "grid.alpha": 0.15,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)
fig, ax = plt.subplots(figsize=(6, 6), dpi=400)
sns.lineplot(
    data=df,
    x=DELTA,
    y=ENERGY,
    units=TERM,
    estimator=None,
    hue=SPIN,
    style=SPIN,
    size=SPIN,
    hue_order=spin_classes,
    palette=spin_colors,
    dashes={ALLOWED: "", FORBIDDEN: (4, 2)},
    sizes={ALLOWED: 3.0, FORBIDDEN: 1.5},
    ax=ax,
)

# High-spin / low-spin crossover
ax.axvline(crossover, color=INK_MUTED, linestyle=(0, (6, 4)), linewidth=1.6, zorder=0)
ax.text(
    crossover - 0.8,
    ENERGY_LIMIT - 7,
    f"high-spin → low-spin\n$\\Delta_o/B$ = {crossover:.1f}",
    ha="right",
    va="center",
    fontsize=8,
    color=INK_MUTED,
    linespacing=1.5,
)

# Term labels. A curve that ends inside the range is labeled at the right edge, nudged
# apart where curves converge; one that rises past the top is labeled where it leaves.
ends = df.groupby(TERM, sort=False).agg(end=(ENERGY, "last"), spin=(SPIN, "first"))
inside = ends[ends["end"] <= ENERGY_LIMIT].sort_values("end")
label_y = 0.0
for term, row in inside.iterrows():
    label_y = max(row["end"], label_y + LABEL_GAP)
    ax.text(FIELD_MAX + 0.6, label_y, term, va="center", fontsize=9, color=spin_colors[row["spin"]], clip_on=False)

exits = []
for term in ends.index[ends["end"] > ENERGY_LIMIT]:
    curve = df[df[TERM] == term]
    exits.append((curve.loc[curve[ENERGY] > ENERGY_LIMIT, DELTA].iloc[0], term, ends.loc[term, "spin"]))
label_x = -np.inf
for exit_x, term, spin in sorted(exits):
    label_x = max(exit_x, label_x + 4.6)
    ax.text(
        label_x, ENERGY_LIMIT + 1.2, term, ha="center", va="bottom", fontsize=9, color=spin_colors[spin], clip_on=False
    )

# Style
ax.set_title(
    "Co$^{2+}$ d$^7$, C/B = 4.63 · line-tanabe-sugano · python · seaborn · anyplot.ai",
    fontsize=10,
    fontweight="medium",
    color=INK,
    pad=22,
)
ax.set_xlabel(DELTA.replace("Δo", "$\\Delta_o$"), fontsize=10)
ax.set_ylabel(ENERGY, fontsize=10)
ax.set_xlim(0, FIELD_MAX)
ax.set_ylim(-1.6, ENERGY_LIMIT)
ax.set_xticks(np.arange(0, FIELD_MAX + 1, 5))
ax.set_yticks(np.arange(0, ENERGY_LIMIT, 10))
ax.tick_params(axis="both", labelsize=8, length=3)
ax.grid(True, alpha=0.15, linewidth=0.8)
ax.legend(*ax.get_legend_handles_labels(), title=None, fontsize=8, loc="upper left", borderpad=0.8)
sns.despine(ax=ax)
fig.subplots_adjust(left=0.1, right=0.87, top=0.9, bottom=0.09)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
