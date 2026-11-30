""" anyplot.ai
sequence-logo-basic: Sequence Logo for Motif Visualization
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 84/100 | Updated: 2026-11-30
"""

import os

import matplotlib.pyplot as plt
import matplotlib.transforms as transforms
import numpy as np
import pandas as pd
from matplotlib.font_manager import FontProperties
from matplotlib.lines import Line2D
from matplotlib.patches import PathPatch
from matplotlib.textpath import TextPath


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Semantic exception of the Imprint palette: the standard nucleotide colors
# A=green, C=blue, G=ochre (orange/yellow), T=red; other letters fall back to the palette
DNA_COLORS = {"A": "#009E73", "C": "#4467A3", "G": "#BD8233", "T": "#AE3030"}

# Columns: set these to your table's column names
POSITION = "Position"  # role: position
LETTER = "Nucleotide"  # role: letter
FREQUENCY = "Relative frequency"  # role: frequency

# Data: replace this block with your own table, for example df = pd.read_csv("motif.csv")
# 10-position ETS-family DNA transcription factor binding site motif
position_freqs = [
    {"A": 0.25, "C": 0.25, "G": 0.25, "T": 0.25},
    {"A": 0.10, "C": 0.60, "G": 0.10, "T": 0.20},
    {"A": 0.05, "C": 0.05, "G": 0.85, "T": 0.05},
    {"A": 0.90, "C": 0.02, "G": 0.03, "T": 0.05},
    {"A": 0.02, "C": 0.02, "G": 0.94, "T": 0.02},
    {"A": 0.02, "C": 0.02, "G": 0.02, "T": 0.94},
    {"A": 0.15, "C": 0.35, "G": 0.15, "T": 0.35},
    {"A": 0.30, "C": 0.20, "G": 0.30, "T": 0.20},
    {"A": 0.05, "C": 0.05, "G": 0.05, "T": 0.85},
    {"A": 0.25, "C": 0.25, "G": 0.25, "T": 0.25},
]
df = pd.DataFrame(
    [
        {POSITION: pos, LETTER: letter, FREQUENCY: freq}
        for pos, freqs in enumerate(position_freqs, start=1)
        for letter, freq in freqs.items()
    ]
)

# Plot
table = df.pivot_table(index=POSITION, columns=LETTER, values=FREQUENCY, sort=False)
letters = list(table.columns)
positions = list(table.index)
max_bits = np.log2(len(letters))  # 2 bits for DNA, about 4.32 for protein

# Information content per position: maximum entropy minus Shannon entropy
freqs = table.to_numpy()
entropy = -np.nansum(np.where(freqs > 0, freqs * np.log2(np.where(freqs > 0, freqs, 1)), 0), axis=1)
info_content = max_bits - entropy

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
fp = FontProperties(family="DejaVu Sans", weight="bold")
bar_width = 0.9

for pos, ic, row in zip(positions, info_content, freqs, strict=True):
    # Least frequent letter at the bottom, most frequent on top
    y_offset = 0.0
    for idx in np.argsort(row, kind="stable"):
        letter = letters[idx]
        h = row[idx] * ic
        if not h > 0.01:
            continue
        tp = TextPath((0, 0), str(letter), size=1, prop=fp)
        bbox = tp.get_extents()
        t = (
            transforms.Affine2D()
            .translate(-bbox.x0, -bbox.y0)
            .scale(bar_width / bbox.width, h / bbox.height)
            .translate(pos - bar_width / 2, y_offset)
        )
        color = DNA_COLORS.get(letter, IMPRINT_PALETTE[idx % len(IMPRINT_PALETTE)])
        ax.add_patch(PathPatch(tp.transformed(t), facecolor=color, edgecolor="none", linewidth=0, zorder=2))
        y_offset += h

# Nucleotide color legend
legend_handles = [
    Line2D(
        [0],
        [0],
        marker="s",
        color="none",
        markerfacecolor=DNA_COLORS.get(lt, IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]),
        markeredgecolor="none",
        markersize=8,
        label=lt,
        linewidth=0,
    )
    for i, lt in enumerate(letters)
]
leg = ax.legend(
    handles=legend_handles,
    title=LETTER,
    loc="upper right",
    fontsize=8,
    title_fontsize=8,
    framealpha=0.9,
    edgecolor=INK_SOFT,
    handletextpad=0.4,
    labelspacing=0.3,
)
leg.get_frame().set_facecolor(ELEVATED_BG)
plt.setp(leg.get_texts(), color=INK_SOFT)
leg.get_title().set_color(INK_SOFT)

# Style
title = "sequence-logo-basic · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12
ax.set_xlim(min(positions) - 0.5, max(positions) + 0.5)
ax.set_ylim(0, max_bits)
ax.set_xticks(positions)
ax.set_xlabel(POSITION, fontsize=10, color=INK)
ax.set_ylabel("Information content (bits)", fontsize=10, color=INK)
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK, zorder=0)

# Save
plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
