"""anyplot.ai
manhattan-gwas: Manhattan Plot for GWAS
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-05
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

# Imprint palette: all eight positions, in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
GENOME_WIDE_P = 5e-8  # conventional genome-wide significance
SUGGESTIVE_P = 1e-5  # conventional suggestive threshold

# Columns: set these to your table's column names
CHROMOSOME = "Chromosome"  # role: chromosome
POSITION = "Position (bp)"  # role: position
P_VALUE = "p-value"  # role: p_value

# Data: replace this block with your own table, for example df = pd.read_csv("gwas.csv")
rng = np.random.default_rng(42)
chrom_lengths_mb = [
    249,
    243,
    198,
    191,
    182,
    171,
    159,
    146,
    141,
    136,
    135,
    134,
    115,
    107,
    102,
    90,
    83,
    80,
    59,
    64,
    47,
    51,
]
n_snps_per_chrom = 500
frames = []
for number, length_mb in enumerate(chrom_lengths_mb, start=1):
    position = np.sort(rng.uniform(0, length_mb * 1e6, n_snps_per_chrom)).astype(int)
    p_value = rng.uniform(0, 1, n_snps_per_chrom)
    # Associated loci: a few strong peaks on three chromosomes
    if number in (6, 11, 16):
        peak = rng.choice(n_snps_per_chrom, rng.integers(3, 8), replace=False)
        p_value[peak] = 10 ** -rng.uniform(8, 15, len(peak))
    # Weaker signals from one continuous range, almost all below genome-wide significance
    weak = rng.choice(n_snps_per_chrom, rng.integers(5, 15), replace=False)
    p_value[weak] = 10 ** -rng.uniform(2.5, 6.8, len(weak))
    frames.append(pd.DataFrame({CHROMOSOME: str(number), POSITION: position, P_VALUE: p_value}))
df = pd.concat(frames, ignore_index=True)

# Plot: reads only df and the constants above
neg_log_p = -np.log10(df[P_VALUE].astype(float))
genome_wide = -np.log10(GENOME_WIDE_P)
suggestive = -np.log10(SUGGESTIVE_P)

# Chromosomes laid end to end: offset = span of all earlier chromosomes (in Mb)
span_mb = df.groupby(CHROMOSOME, sort=False)[POSITION].max() / 1e6
offset_mb = span_mb.cumsum() - span_mb
x_mb = df[POSITION].astype(float) / 1e6 + df[CHROMOSOME].map(offset_mb)
rank = df[CHROMOSOME].map({name: i for i, name in enumerate(span_mb.index)})
total_mb = float(span_mb.sum())

significant = neg_log_p >= genome_wide
groups = {
    "Odd chromosomes": (~significant & (rank % 2 == 0), 3.5),
    "Even chromosomes": (~significant & (rank % 2 == 1), 3.5),
    "Genome-wide hits": (significant, 8),
}

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=IMPRINT_PALETTE,
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=2.5,
)

chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title="manhattan-gwas · python · pygal · anyplot.ai",
    x_title=CHROMOSOME,
    y_title="−log₁₀(p-value)",
    legend_at_bottom=True,
    legend_at_bottom_columns=3,
    legend_box_size=32,
    stroke=False,
    dots_size=3.5,
    show_x_guides=False,
    show_y_guides=True,
    x_label_rotation=0,
    range=(0, float(np.ceil(max(neg_log_p.max(), genome_wide))) + 1),
    xrange=(0, total_mb),
    explicit_size=True,
    margin=40,
    margin_bottom=130,
)

# Chromosome numbers centered under their own stretch of the axis
chart.x_labels = [{"label": name, "value": float(offset_mb[name] + span_mb[name] / 2)} for name in span_mb.index]

for name, (mask, dot_size) in groups.items():
    points = [
        {"value": (float(x), float(y)), "label": f"Chr {c}: {pos / 1e6:.1f} Mb, −log₁₀(p) = {y:.2f}"}
        for x, y, c, pos in zip(x_mb[mask], neg_log_p[mask], df[CHROMOSOME][mask], df[POSITION][mask], strict=True)
    ]
    chart.add(name, points, stroke=False, show_dots=True, dots_size=dot_size)

# Threshold lines: two points each, stroked and dashed
dash = {"width": 7, "dasharray": "36, 20"}
chart.add(
    "Genome-wide (5×10⁻⁸)", [(0, genome_wide), (total_mb, genome_wide)], stroke=True, show_dots=False, stroke_style=dash
)
chart.add(
    "Suggestive (1×10⁻⁵)", [(0, suggestive), (total_mb, suggestive)], stroke=True, show_dots=False, stroke_style=dash
)

# Save
chart.render_to_file(f"plot-{THEME}.html")
chart.render_to_png(f"plot-{THEME}.png")
