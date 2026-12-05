""" anyplot.ai
line-tanabe-sugano: Tanabe-Sugano Diagram for Crystal Field Theory
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-05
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

# Imprint palette — spin-allowed is position 1 (brand green), spin-forbidden position 2
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
ALLOWED = "spin-allowed (quartet)"
FORBIDDEN = "spin-forbidden (doublet)"
SPIN_COLORS = {ALLOWED: IMPRINT_PALETTE[0], FORBIDDEN: IMPRINT_PALETTE[1]}

# Constants
E_WINDOW = 80  # E/B window of a Tanabe-Sugano diagram: terms above it are not drawn

# Columns of the curve table
DELTA_OVER_B = "delta_over_b"  # role: delta_over_b
ENERGY_OVER_B = "energy_over_b"  # role: energy_over_b
TERM = "term"  # role: term
SPIN_CLASS = "spin_class"  # role: extra

# Data — d7 (Co2+) in an octahedral field: the Tanabe-Sugano matrices in the
# strong-field basis, written in units of B with Dq/B on the diagonal
# (Tanabe & Sugano, J. Phys. Soc. Jpn. 9, 753 (1954); C/B is their d7 value).
C_OVER_B = 4.633
delta_over_b = np.linspace(0, 40, 401)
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

# Every root of every block that reaches the plotted window is its own term, so
# both partners of each avoided crossing are kept. A repeated symbol carries its
# parent free-ion term (the 4T1g pair) or its root index counted from below.
block_symbols = {
    "4T1": "^{4}T_{1g}",
    "4T2": "^{4}T_{2g}",
    "4A2": "^{4}A_{2g}",
    "2A1": "^{2}A_{1g}",
    "2A2": "^{2}A_{2g}",
    "2E": "^{2}E_{g}",
    "2T1": "^{2}T_{1g}",
    "2T2": "^{2}T_{2g}",
}
parent_terms = {"4T1": ["(F)", "(P)"]}
terms = [
    (
        f"${block_symbols[block]}"
        + (parent_terms[block][root] if block in parent_terms else f"({root + 1})" if roots.shape[1] > 1 else "")
        + "$",
        block,
        root,
        ALLOWED if block.startswith("4") else FORBIDDEN,
    )
    for block, roots in block_roots.items()
    for root in range(roots.shape[1])
    if (roots[:, root] - ground_energy).min() < E_WINDOW
]

curves = pd.concat(
    [
        pd.DataFrame(
            {
                DELTA_OVER_B: delta_over_b,
                ENERGY_OVER_B: block_roots[block][:, root] - ground_energy,
                TERM: term,
                SPIN_CLASS: spin_class,
            }
        )
        for term, block, root, spin_class in terms
    ],
    ignore_index=True,
)
crossover = np.interp(0.0, block_roots["4T1"][:, 0] - block_roots["2E"][:, 0], delta_over_b)

# Plot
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
    data=curves,
    x=DELTA_OVER_B,
    y=ENERGY_OVER_B,
    units=TERM,
    estimator=None,
    hue=SPIN_CLASS,
    style=SPIN_CLASS,
    size=SPIN_CLASS,
    hue_order=[ALLOWED, FORBIDDEN],
    palette=SPIN_COLORS,
    dashes={ALLOWED: "", FORBIDDEN: (4, 2)},
    sizes={ALLOWED: 3.0, FORBIDDEN: 1.5},
    ax=ax,
)

# High-spin / low-spin crossover
ax.axvline(crossover, color=INK_MUTED, linestyle=(0, (6, 4)), linewidth=1.6, zorder=0)
ax.text(
    crossover + 0.6,
    0.2,
    f"high-spin → low-spin\n$\\Delta_o/B$ = {crossover:.1f}",
    transform=ax.get_xaxis_transform(),
    ha="left",
    va="center",
    fontsize=8,
    color=INK_MUTED,
    linespacing=1.5,
)

# Term labels: a curve that ends inside the window is labeled at the right edge,
# one that leaves through the top above the frame where it exits; both rows are
# nudged apart where curves converge (the top one in two staggered lines)
x_max = curves[DELTA_OVER_B].max()
label_gap = 0.125 * x_max
exits = sorted(
    (curve[DELTA_OVER_B].to_numpy()[above.argmax()], term, curve[SPIN_CLASS].iloc[0])
    for term, curve in curves.groupby(TERM, sort=False)
    if (above := curve[ENERGY_OVER_B].to_numpy() > E_WINDOW)[-1]
)
top_rows = [-np.inf, -np.inf]
for exit_x, term, spin_class in exits:
    row = next((i for i, last in enumerate(top_rows) if exit_x - last >= label_gap), int(np.argmin(top_rows)))
    top_rows[row] = max(exit_x, top_rows[row] + label_gap)
    ax.text(
        top_rows[row],
        E_WINDOW + 1.2 + 3.6 * row,
        term,
        ha="center",
        va="bottom",
        fontsize=8,
        color=SPIN_COLORS[spin_class],
    )
label_y = -np.inf
right_labels = curves[curves[DELTA_OVER_B] == x_max].sort_values(ENERGY_OVER_B)
for end_energy, term, spin_class in right_labels[[ENERGY_OVER_B, TERM, SPIN_CLASS]].itertuples(index=False):
    if end_energy <= E_WINDOW:
        label_y = max(end_energy, label_y + 2.6)
        ax.text(x_max + 0.8, label_y, term, va="center", fontsize=8, color=SPIN_COLORS[spin_class], clip_on=False)

# Style
ax.set_title(
    "Co$^{2+}$ d$^7$, C/B = 4.63 · line-tanabe-sugano · python · seaborn · anyplot.ai",
    fontsize=10,
    fontweight="medium",
    color=INK,
    pad=40,
)
ax.set_xlabel("Ligand-field strength $\\Delta_o/B$", fontsize=10)
ax.set_ylabel("Term energy above ground term $E/B$", fontsize=10)
ax.set_xlim(0, x_max)
ax.set_ylim(-1.6, E_WINDOW)
ax.set_yticks(np.arange(0, E_WINDOW + 1, 10))
ax.tick_params(axis="both", labelsize=8, length=3)
ax.grid(True, alpha=0.15, linewidth=0.8)
sns.move_legend(
    ax, "upper center", bbox_to_anchor=(0.5, -0.1), ncol=2, title=None, fontsize=8, frameon=False, columnspacing=2.5
)
sns.despine(ax=ax)
fig.subplots_adjust(left=0.1, right=0.87, top=0.87, bottom=0.13)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
