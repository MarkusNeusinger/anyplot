"""anyplot.ai
sequence-logo-basic: Sequence Logo for Motif Visualization
Library: seaborn 0.13.2 | Python 3.13.13
Quality: pending | Updated: 2026-06-02
"""

import os

import matplotlib.pyplot as plt
import matplotlib.transforms as mtransforms
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.font_manager import FontProperties
from matplotlib.patches import PathPatch
from matplotlib.textpath import TextPath


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette in the order of the sorted letters: for DNA, A=green, C=blue, G=ochre, T=red
IMPRINT_PALETTE = ["#009E73", "#4467A3", "#BD8233", "#AE3030", "#C475FD", "#2ABCCD", "#954477", "#99B314"]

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
        "grid.color": INK_SOFT,
        "grid.alpha": 0.15,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Constants
LETTER_WIDTH = 0.78  # share of a position's slot that a glyph fills
MIN_HEIGHT = 0.01  # glyphs shorter than this (in bits) are skipped

POSITION = "Position"  # role: position
LETTER = "Base"  # role: letter
FREQUENCY = "Relative frequency"  # role: frequency

# Data: replace this block with your own table, for example df = pd.read_csv("motif.csv")
# 10-position DNA motif; conserved core at positions 2-5, peak at position 3 (strong G)
motif = {
    1: [0.30, 0.25, 0.30, 0.15],
    2: [0.05, 0.10, 0.05, 0.80],
    3: [0.03, 0.04, 0.90, 0.03],
    4: [0.75, 0.10, 0.10, 0.05],
    5: [0.10, 0.60, 0.20, 0.10],
    6: [0.25, 0.25, 0.30, 0.20],
    7: [0.55, 0.15, 0.20, 0.10],
    8: [0.26, 0.24, 0.26, 0.24],
    9: [0.10, 0.15, 0.10, 0.65],
    10: [0.05, 0.80, 0.10, 0.05],
}
df = pd.DataFrame(
    [(pos, base, freq) for pos, freqs in motif.items() for base, freq in zip("ACGT", freqs, strict=True)],
    columns=[POSITION, LETTER, FREQUENCY],
)

# Plot
# Information content (bits) per position: IC = log2(alphabet size) + sum(f * log2(f))
n_letters = df[LETTER].nunique()
freq = df[FREQUENCY].to_numpy()
df["_plogp"] = np.where(freq > 0, freq * np.log2(np.where(freq > 0, freq, 1)), 0.0)
letter_colors = {
    letter: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, letter in enumerate(sorted(df[LETTER].dropna().unique()))
}
info_content = np.log2(n_letters) + df.groupby(POSITION)["_plogp"].sum()
positions = info_content.index.to_numpy()

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)

fp = FontProperties(family="monospace", weight="bold")
for pos, group in df.groupby(POSITION):
    y_offset = 0.0
    # Least frequent first, so the most frequent letter ends on top
    for _, row in group.sort_values(FREQUENCY).iterrows():
        height = row[FREQUENCY] * info_content[pos]
        if height < MIN_HEIGHT:
            continue
        glyph = TextPath((0, 0), row[LETTER], size=1, prop=fp)
        box = glyph.get_extents()
        scale_x = LETTER_WIDTH / box.width
        scale_y = height / box.height
        tx = pos - LETTER_WIDTH / 2 - box.x0 * scale_x
        ty = y_offset - box.y0 * scale_y
        transform = mtransforms.Affine2D().scale(scale_x, scale_y).translate(tx, ty) + ax.transData
        ax.add_patch(PathPatch(glyph, facecolor=letter_colors[row[LETTER]], edgecolor="none", transform=transform))
        y_offset += height

ax.set_xlim(positions.min() - 0.6, positions.max() + 0.6)
ax.set_ylim(0, np.log2(n_letters) * 1.05)
ax.set_xticks(positions)
ax.set_title("sequence-logo-basic · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", pad=8)
ax.set_xlabel(POSITION, fontsize=10)
ax.set_ylabel("Information content (bits)", fontsize=10)
ax.tick_params(axis="both", labelsize=8)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.5, color=INK_SOFT)
ax.set_axisbelow(True)
sns.despine(ax=ax)

# Save
plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
