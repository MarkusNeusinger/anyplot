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
from matplotlib.ticker import MultipleLocator


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
ALLOWED = "spin-allowed (quartet)"  # same multiplicity as the high-spin ground term
FORBIDDEN = "spin-forbidden (doublet)"
SPIN_COLORS = {ALLOWED: IMPRINT_PALETTE[0], FORBIDDEN: IMPRINT_PALETTE[1]}
E_WINDOW = 82  # top of the plotted E/B range; roots that rise above it leave through the top edge

# Columns: set these to your table's column names
DELTA = "Ligand-field strength $\\Delta_o/B$"  # role: delta_over_b
ENERGY = "Term energy above ground term $E/B$"  # role: energy_over_b
TERM = "Term"  # role: term
SPIN = "Spin class"  # role: spin_allowed

# Data: replace this block with your own table of term energies, one row per term and field strength.
# d7 (Co2+) in an octahedral field: the Tanabe-Sugano matrices in the strong-field basis, written
# in units of B with Dq/B on the diagonal (Tanabe & Sugano, J. Phys. Soc. Jpn. 9, 753 (1954)).
C_OVER_B = 4.633
delta_over_b = np.linspace(0, 30, 301)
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

# Diagonalize every symmetry block at each field strength; roots come out ascending, so terms of
# the same symmetry and spin only ever approach, never cross. Every root is kept.
roots = {}
for block, (diagonal, off_diagonal) in ts_blocks.items():
    size = len(diagonal)
    matrices = np.zeros((delta_over_b.size, size, size))
    for i, element in enumerate(diagonal):
        matrices[:, i, i] = element
    for (i, j), element in off_diagonal.items():
        matrices[:, i, j] = matrices[:, j, i] = element
    roots[block] = np.linalg.eigvalsh(matrices)

# Energies are measured from the ground term, which switches from the high-spin 4T1g to the
# low-spin 2Eg at the crossover and kinks every curve there
ground_energy = np.min([roots["4T1"][:, 0], roots["2E"][:, 0]], axis=0)
parent_terms = {("4T1", 0): "(F)", ("4T1", 1): "(P)"}
frames = []
for block, energies in roots.items():
    for root in range(energies.shape[1]):
        if energies[:, root].min() - ground_energy[np.argmin(energies[:, root])] >= E_WINDOW:
            continue
        numeral = "" if block[1] == "E" else block[2]
        suffix = parent_terms.get((block, root), f"({root + 1})" if energies.shape[1] > 1 else "")
        frames.append(
            pd.DataFrame(
                {
                    DELTA: delta_over_b,
                    ENERGY: energies[:, root] - ground_energy,
                    TERM: f"$^{{{block[0]}}}{block[1]}_{{{numeral}g}}${suffix}",
                    SPIN: ALLOWED if block[0] == "4" else FORBIDDEN,
                }
            )
        )
df = pd.concat(frames, ignore_index=True)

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
    data=df,
    x=DELTA,
    y=ENERGY,
    units=TERM,
    estimator=None,
    hue=SPIN,
    style=SPIN,
    size=SPIN,
    hue_order=[ALLOWED, FORBIDDEN],
    palette=SPIN_COLORS,
    dashes={ALLOWED: "", FORBIDDEN: (4, 2)},
    sizes={ALLOWED: 3.0, FORBIDDEN: 1.5},
    ax=ax,
)

# High-spin / low-spin crossover: where the lowest doublet drops below the lowest quartet
lowest = df.pivot_table(index=DELTA, columns=SPIN, values=ENERGY, aggfunc="min")
crossover = np.interp(0.0, lowest[ALLOWED] - lowest[FORBIDDEN], lowest.index)
ax.axvline(crossover, color=INK_MUTED, linestyle=(0, (6, 4)), linewidth=1.6, zorder=0)
ax.text(
    crossover + 0.8,
    0.16 * E_WINDOW,
    f"high-spin → low-spin\n$\\Delta_o/B$ = {crossover:.1f}",
    ha="left",
    va="center",
    fontsize=8,
    color=INK_MUTED,
    linespacing=1.5,
)

# Term labels at the right edge, nudged apart where curves converge; a curve that leaves through
# the top edge is labeled where it exits
x_right = df[DELTA].max()
ends = []
for term, curve in df.groupby(TERM, sort=False):
    spin = curve[SPIN].iloc[0]
    if curve[ENERGY].iloc[-1] <= E_WINDOW:
        ends.append((curve[ENERGY].iloc[-1], term, spin))
    else:
        x_exit = np.interp(E_WINDOW, curve[ENERGY], curve[DELTA])
        ax.text(
            x_exit, E_WINDOW + 0.8, term, ha="center", va="bottom", fontsize=9, color=SPIN_COLORS[spin], clip_on=False
        )
label_y = -np.inf
for end_energy, term, spin in sorted(ends):
    label_y = max(end_energy, label_y + 3.0)
    ax.text(x_right + 0.6, label_y, term, va="center", fontsize=9, color=SPIN_COLORS[spin], clip_on=False)

# Style
ax.set_title(
    "Co$^{2+}$ d$^7$, C/B = 4.63 · line-tanabe-sugano · python · seaborn · anyplot.ai",
    fontsize=10,
    fontweight="medium",
    color=INK,
    pad=22,
)
ax.set_xlabel(DELTA, fontsize=10)
ax.set_ylabel(ENERGY, fontsize=10)
ax.set_xlim(df[DELTA].min(), x_right)
ax.set_ylim(-0.02 * E_WINDOW, E_WINDOW)
ax.xaxis.set_major_locator(MultipleLocator(5))
ax.yaxis.set_major_locator(MultipleLocator(10))
ax.tick_params(axis="both", labelsize=8, length=3)
ax.grid(True, alpha=0.15, linewidth=0.8)
ax.legend(
    *ax.get_legend_handles_labels(),
    title=None,
    fontsize=8,
    loc="upper center",
    bbox_to_anchor=(0.5, -0.1),
    ncol=2,
    borderpad=0.8,
)
sns.despine(ax=ax)
fig.subplots_adjust(left=0.1, right=0.86, top=0.9, bottom=0.17)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
