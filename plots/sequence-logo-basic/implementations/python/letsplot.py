"""anyplot.ai
sequence-logo-basic: Sequence Logo for Motif Visualization
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os

import numpy as np
import pandas as pd
from lets_plot import *


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette, canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Standard DNA scheme as Imprint colors: A green, C blue, G ochre, T red
NUCLEOTIDE_COLORS = {"A": IMPRINT_PALETTE[0], "C": IMPRINT_PALETTE[2], "G": IMPRINT_PALETTE[3], "T": IMPRINT_PALETTE[4]}
MAX_BITS = 2.0  # information content of a fully conserved DNA position
COLUMN_FILL = 0.9  # share of the unit position width a letter glyph spans

# Columns: set these to your table's column names
POSITION = "Position"  # role: position
LETTER = "Nucleotide"  # role: letter
FREQUENCY = "Frequency"  # role: frequency

# Data: replace this block with your own table, for example df = pd.read_csv("motif.csv")
# 10-position TATA-box transcription factor binding site motif
motif = [
    {"A": 0.25, "C": 0.25, "G": 0.25, "T": 0.25},
    {"A": 0.10, "C": 0.05, "G": 0.05, "T": 0.80},
    {"A": 0.85, "C": 0.05, "G": 0.05, "T": 0.05},
    {"A": 0.05, "C": 0.05, "G": 0.05, "T": 0.85},
    {"A": 0.90, "C": 0.02, "G": 0.02, "T": 0.06},
    {"A": 0.60, "C": 0.05, "G": 0.05, "T": 0.30},
    {"A": 0.15, "C": 0.05, "G": 0.70, "T": 0.10},
    {"A": 0.05, "C": 0.80, "G": 0.10, "T": 0.05},
    {"A": 0.30, "C": 0.30, "G": 0.20, "T": 0.20},
    {"A": 0.25, "C": 0.25, "G": 0.25, "T": 0.25},
]
df = pd.DataFrame(
    [
        {POSITION: pos, LETTER: letter, FREQUENCY: freq}
        for pos, freqs in enumerate(motif, start=1)
        for letter, freq in freqs.items()
    ]
)

# Plot: reads only df and the constants above
# Information content per position: IC = 2 - Shannon entropy; each letter gets its frequency share
df["_plogp"] = df[FREQUENCY] * np.log2(df[FREQUENCY].where(df[FREQUENCY] > 0, 1.0))
info = MAX_BITS + df.groupby(POSITION)["_plogp"].sum()
df["bits"] = df[FREQUENCY] * df[POSITION].map(info)
df["info_bits"] = df[POSITION].map(info).round(3)

# Stack ascending by frequency so the most frequent letter sits on top
df = df.sort_values([POSITION, FREQUENCY], kind="stable").reset_index(drop=True)
df["ymax"] = df.groupby(POSITION)["bits"].cumsum()
df["ymin"] = df["ymax"] - df["bits"]

# Letter outlines in the unit square, stretched into each letter's box below
arc = np.radians(np.linspace(40, 320, 40))
arc_g = np.radians(np.linspace(40, 360, 40))
inner = np.radians(np.linspace(320, 40, 40))


def ring(t, rx, ry):
    return np.column_stack([0.5 + rx * np.cos(t), 0.5 + ry * np.sin(t)])


# Any other letter (protein, RNA) falls back to a plain box
BOX = np.array([(0, 0), (1, 0), (1, 1), (0, 1)])
outlines = {
    "A": (
        np.array([(0, 0), (0.25, 0), (0.32, 0.25), (0.68, 0.25), (0.75, 0), (1, 0), (0.62, 1), (0.38, 1)]),
        [np.array([(0.37, 0.45), (0.63, 0.45), (0.5, 0.8)])],
    ),
    "C": (np.vstack([ring(arc, 0.5, 0.5), ring(inner, 0.27, 0.3)]), []),
    "G": (
        np.vstack(
            [
                ring(arc_g, 0.5, 0.5),
                [(0.55, 0.5), (0.55, 0.32), (0.76, 0.32)],
                ring(np.radians(np.linspace(325, 40, 30)), 0.27, 0.3),
            ]
        ),
        [],
    ),
    "T": (np.array([(0, 1), (1, 1), (1, 0.8), (0.62, 0.8), (0.62, 0), (0.38, 0), (0.38, 0.8), (0, 0.8)]), []),
}

df["freq_text"] = (df[FREQUENCY] * 100).round(0).astype("Int64").astype(str) + " %"
df["info_text"] = df["info_bits"].astype(str) + " bits"
glyph_rows, hole_rows = [], []
for row in df.dropna(subset=[POSITION, FREQUENCY, "ymin", "bits"]).to_dict("records"):
    outer, holes = outlines.get(row[LETTER], (BOX, []))
    left = row[POSITION] - COLUMN_FILL / 2
    key = f"{row[POSITION]}-{row[LETTER]}"
    meta = {"letter": row[LETTER], "freq_text": row["freq_text"], "info_text": row["info_text"]}
    for ring_xy, target, tag in [(outer, glyph_rows, "o")] + [(h, hole_rows, f"h{i}") for i, h in enumerate(holes)]:
        for ux, uy in ring_xy:
            target.append({"x": left + COLUMN_FILL * ux, "y": row["ymin"] + row["bits"] * uy, "grp": key + tag, **meta})
glyphs = pd.DataFrame(glyph_rows)
holes = pd.DataFrame(hole_rows)

top = df["ymax"].max()
title = "sequence-logo-basic · python · letsplot · anyplot.ai"
title_size = round(16 * min(1.0, 67 / len(title)))

plot = (
    ggplot()
    # Each letter is a glyph polygon stretched to fill its frequency share of the stack
    + geom_polygon(
        aes(x="x", y="y", group="grp", fill="letter"),
        data=glyphs,
        color=PAGE_BG,
        size=0.1,
        tooltips=layer_tooltips()
        .title("@letter")
        .line("Frequency: @freq_text")
        .line("Position information: @info_text"),
    )
    # Counters (the hole of an A) are cut out in the page color
    + geom_polygon(aes(x="x", y="y", group="grp"), data=holes, fill=PAGE_BG, color=PAGE_BG, size=0.1, tooltips="none")
    + scale_fill_manual(values=NUCLEOTIDE_COLORS, breaks=list(NUCLEOTIDE_COLORS))
    + scale_x_continuous(
        breaks=sorted(df[POSITION].unique()), limits=[df[POSITION].min() - 0.6, df[POSITION].max() + 0.6]
    )
    + scale_y_continuous(limits=[0, top * 1.1], expand=[0, 0])
    + labs(x=POSITION, y="Information content (bits)", title=title, fill=LETTER)
    + theme_minimal()
    + theme(
        plot_title=element_text(size=title_size, face="bold", color=INK),
        axis_title=element_text(size=12, color=INK),
        axis_text=element_text(size=10, color=INK_SOFT),
        legend_title=element_text(size=11, face="bold", color=INK),
        legend_text=element_text(size=10, color=INK_SOFT),
        axis_line=element_line(color=INK_SOFT, size=0.5),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        panel_grid_major_y=element_line(color=GRID, size=0.3),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
    )
    + ggsize(800, 450)
)

ggsave(plot, f"plot-{THEME}.png", scale=4, path=".")
ggsave(plot, f"plot-{THEME}.html", path=".")
