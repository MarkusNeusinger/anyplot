"""anyplot.ai
sequence-logo-basic: Sequence Logo for Motif Visualization
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

import os

import numpy as np
import pandas as pd
from matplotlib.font_manager import FontProperties
from matplotlib.path import Path
from matplotlib.textpath import TextPath
from plotnine import (
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_polygon,
    ggplot,
    labs,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Standard DNA colors (semantic exception of the Imprint palette): A green, C blue, G ochre, T red
SEMANTIC = {"A": IMPRINT_PALETTE[0], "C": IMPRINT_PALETTE[2], "G": IMPRINT_PALETTE[3], "T": IMPRINT_PALETTE[4]}
GLYPH_WIDTH = 0.8  # share of the position's unit width that a letter fills

# Columns: set these to your table's column names
POSITION = "Position"  # role: position
LETTER = "Nucleotide"  # role: letter
FREQUENCY = "Frequency"  # role: frequency

# Data: replace this block with your own table, for example df = pd.read_csv("motif.csv")
# 10-position DNA transcription factor binding site motif, one row per position and letter
motif = [
    {"A": 0.05, "C": 0.80, "G": 0.05, "T": 0.10},
    {"A": 0.70, "C": 0.05, "G": 0.20, "T": 0.05},
    {"A": 0.05, "C": 0.05, "G": 0.85, "T": 0.05},
    {"A": 0.10, "C": 0.10, "G": 0.10, "T": 0.70},
    {"A": 0.25, "C": 0.25, "G": 0.25, "T": 0.25},
    {"A": 0.60, "C": 0.10, "G": 0.20, "T": 0.10},
    {"A": 0.05, "C": 0.05, "G": 0.05, "T": 0.85},
    {"A": 0.90, "C": 0.02, "G": 0.05, "T": 0.03},
    {"A": 0.05, "C": 0.10, "G": 0.75, "T": 0.10},
    {"A": 0.15, "C": 0.55, "G": 0.15, "T": 0.15},
]
df = pd.DataFrame(
    {
        POSITION: [pos for pos, freqs in enumerate(motif, start=1) for _ in freqs],
        LETTER: [letter for freqs in motif for letter in freqs],
        FREQUENCY: [freq for freqs in motif for freq in freqs.values()],
    }
)

# Plot: reads only df and the constants above
letters = df[LETTER].unique().tolist()
fill_colors = {
    letter: SEMANTIC.get(letter, IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]) for i, letter in enumerate(letters)
}

# Information content per position: the maximum entropy minus the observed entropy, in bits
freq = df[FREQUENCY].where(df[FREQUENCY] > 0)
entropy = -(freq * np.log2(freq)).groupby(df[POSITION], sort=False).sum()
information = (np.log2(len(letters)) - entropy).clip(lower=0)

# Stack heights: the letter's share of the position's information content, most frequent on top
stack = df[df[FREQUENCY] > 0].sort_values([POSITION, FREQUENCY], kind="stable")
stack["height"] = stack[FREQUENCY] * stack[POSITION].map(information)
stack["ymax"] = stack.groupby(POSITION, sort=False)["height"].cumsum()
stack["ymin"] = stack["ymax"] - stack["height"]

# Glyph outlines from the bold sans font, each stretched to fill its cell exactly
bold = FontProperties(family="DejaVu Sans", weight="bold")
outlines = {}
for letter in letters:
    # Sample every Bezier segment of the glyph at 40 points so the curves of C and G stay round
    rings, ring = [], []
    for bezier, code in TextPath((0, 0), letter, size=1, prop=bold).iter_bezier():
        if code == Path.CLOSEPOLY:
            rings.append(np.array(ring))
            ring = []
        else:
            ring.extend(bezier(t) for t in np.linspace(0, 1, 40))
    if ring:
        rings.append(np.array(ring))
    low = np.min([ring.min(axis=0) for ring in rings], axis=0)
    span = np.max([ring.max(axis=0) for ring in rings], axis=0) - low
    area = [0.5 * np.sum(r[:-1, 0] * r[1:, 1] - r[1:, 0] * r[:-1, 1]) for r in rings]
    outer_sign = np.sign(area[int(np.argmax(np.abs(area)))])
    outlines[letter] = [((ring - low) / span, np.sign(a) != outer_sign) for ring, a in zip(rings, area, strict=True)]

shape_rows = []
for gid, seg in enumerate(stack.to_dict("records")):
    pos, letter = seg[POSITION], seg[LETTER]
    for ring_id, (ring, is_hole) in enumerate(outlines[letter]):
        shape_rows.append(
            pd.DataFrame(
                {
                    "x": pos + (ring[:, 0] - 0.5) * GLYPH_WIDTH,
                    "y": seg["ymin"] + ring[:, 1] * seg["height"],
                    "shape": f"{gid}-{ring_id}",
                    "hole": is_hole,
                    LETTER: letter,
                }
            )
        )
shapes = pd.concat(shape_rows, ignore_index=True)
solid, holes = shapes[~shapes["hole"]], shapes[shapes["hole"]]

# Ticks every 0.5 bits (scaled to the data's magnitude), up to the first tick above the tallest stack
top = stack["ymax"].max()
tick_step = 0.5 * 10 ** np.floor(np.log10(top))
y_breaks = (np.arange(np.ceil(top / tick_step) + 1) * tick_step).tolist()

title = "sequence-logo-basic · python · plotnine · anyplot.ai"

plot = (
    ggplot()
    + geom_polygon(solid, aes(x="x", y="y", group="shape", fill=LETTER), color="none")
    + geom_polygon(holes, aes(x="x", y="y", group="shape"), fill=PAGE_BG, color="none")
    + scale_fill_manual(values=fill_colors, limits=letters)
    + scale_x_continuous(breaks=sorted(df[POSITION].unique().tolist()), minor_breaks=[])
    + scale_y_continuous(breaks=y_breaks, limits=(0, y_breaks[-1]), expand=(0, 0, 0.02, 0))
    + labs(x=POSITION, y="Information content (bits)", fill=LETTER, title=title)
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_title=element_text(size=12, color=INK, fontweight="bold"),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        legend_title=element_text(size=9, color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        panel_grid_major_y=element_line(color=INK, size=0.3, alpha=0.15),
        panel_border=element_blank(),
        axis_line_x=element_line(color=INK_SOFT, size=0.6),
        axis_line_y=element_line(color=INK_SOFT, size=0.6),
        plot_background=element_rect(fill=PAGE_BG, color="none"),
        panel_background=element_rect(fill=PAGE_BG, color="none"),
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
