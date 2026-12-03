"""anyplot.ai
manhattan-gwas: Manhattan Plot for GWAS
Library: pygal 3.1.0 | Python 3.13.13
Quality: pending | Updated: 2026-05-15
"""

import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
GENOME_WIDE = -np.log10(5e-8)  # genome-wide significance threshold, about 7.3
SUGGESTIVE = 5.0  # -log10(1e-5)

# Columns: set these to your table's column names
CHROMOSOME = "Chromosome"  # role: chromosome
POSITION = "Position (Mb)"  # role: position
P_VALUE = "p-value"  # role: p_value

# Data: replace this block with your own table, for example df = pd.read_csv("gwas.csv")
rng = np.random.default_rng(42)
chrom_lengths = {
    "1": 249,
    "2": 243,
    "3": 198,
    "4": 191,
    "5": 182,
    "6": 171,
    "7": 159,
    "8": 146,
    "9": 141,
    "10": 136,
    "11": 135,
    "12": 134,
    "13": 115,
    "14": 107,
    "15": 102,
    "16": 90,
    "17": 83,
    "18": 80,
    "19": 59,
    "20": 64,
    "21": 47,
    "22": 51,
}
n_snps = 500
blocks = []
for chrom, length in chrom_lengths.items():
    pvalues = rng.uniform(0, 1, n_snps)
    if chrom in ("6", "11", "16"):  # strong association peaks
        hits = rng.choice(n_snps, rng.integers(3, 8), replace=False)
        pvalues[hits] = 10 ** (-rng.uniform(8, 15, len(hits)))
    sugg = rng.choice(n_snps, rng.integers(5, 15), replace=False)  # suggestive signals
    pvalues[sugg] = 10 ** (-rng.uniform(5, 7, len(sugg)))
    blocks.append(
        pd.DataFrame({CHROMOSOME: chrom, POSITION: np.sort(rng.uniform(0, length, n_snps)), P_VALUE: pvalues})
    )
df = pd.concat(blocks, ignore_index=True)

# Plot: reads only df and the constants above
chrom_order = pd.unique(df[CHROMOSOME])
extent = df.groupby(CHROMOSOME, sort=False)[POSITION].max()
offsets = extent.cumsum() - extent
total = float(extent.sum())
x = df[POSITION] + df[CHROMOSOME].map(offsets)
y = -np.log10(df[P_VALUE])
hit = y >= GENOME_WIDE
odd = pd.Series(pd.factorize(df[CHROMOSOME])[0] % 2 == 0, index=df.index)


def points(mask):
    """pygal points with a tooltip for every variant in the mask."""
    return [
        {"value": (px, py), "label": f"Chr {c}: {pos:.1f} Mb, -log₁₀(p)={py:.2f}"}
        for px, py, c, pos in zip(x[mask], y[mask], df[CHROMOSOME][mask], df[POSITION][mask], strict=True)
    ]


style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=IMPRINT_PALETTE,
    title_font_size=66,
    label_font_size=38,
    major_label_font_size=38,
    legend_font_size=40,
    value_font_size=36,
    stroke_width=3,
)

chart = pygal.XY(
    width=3200,
    height=1800,
    style=style,
    title="manhattan-gwas · python · pygal · anyplot.ai",
    x_title=CHROMOSOME,
    y_title="-log₁₀(p-value)",
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=3,
    legend_box_size=34,
    stroke=False,
    dots_size=3,
    show_x_guides=False,
    show_y_guides=True,
    truncate_label=-1,
    range=(min(0.0, float(np.floor(y.min()))), float(np.ceil(y.max())) + 1),
    xrange=(0, total),
    explicit_size=True,
    x_labels=[{"value": float(offsets[c] + extent[c] / 2), "label": c} for c in chrom_order],
    margin=30,
    margin_bottom=150,
)

chart.add("Odd chromosomes", points(~hit & odd))
chart.add("Even chromosomes", points(~hit & ~odd))
chart.add("Genome-wide significant", points(hit), dots_size=8)
chart.add(
    f"p = 5×10⁻⁸ ({GENOME_WIDE:.1f})",
    [(0, GENOME_WIDE), (total, GENOME_WIDE)],
    stroke=True,
    show_dots=False,
    stroke_style={"width": 5, "dasharray": "28, 16"},
)
chart.add(
    f"p = 1×10⁻⁵ ({SUGGESTIVE:.0f})",
    [(0, SUGGESTIVE), (total, SUGGESTIVE)],
    stroke=True,
    show_dots=False,
    stroke_style={"width": 5, "dasharray": "28, 16"},
)

# Output
chart.render_to_file(f"plot-{THEME}.html")
chart.render_to_png(f"plot-{THEME}.png")
