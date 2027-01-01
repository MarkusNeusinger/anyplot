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
GRID = "#E3E0D3" if THEME == "light" else "#34342F"  # pale, solid gridlines

# Imprint palette: all eight positions, in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
GENOME_WIDE_P = 5e-8  # conventional genome-wide significance
SUGGESTIVE_P = 1e-5  # conventional suggestive threshold
BACKGROUND_DOT_RADIUS = 3.5  # 7 px wide
HIT_DOT_RADIUS = 8  # 16 px wide, over twice the others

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
# Lead variant per associated locus: chromosome -> (position in Mb, -log10 p)
loci = {6: (88.4, 13.0), 11: (61.0, 10.5), 16: (47.5, 14.5)}
n_neighbors = 120
locus_reach_mb = 1.5
frames = []
for number, length_mb in enumerate(chrom_lengths_mb, start=1):
    position = np.sort(rng.uniform(0, length_mb * 1e6, n_snps_per_chrom)).astype(int)
    p_value = rng.uniform(0, 1, n_snps_per_chrom)
    frame = pd.DataFrame({CHROMOSOME: str(number), POSITION: position, P_VALUE: p_value})
    if number in loci:
        # A lead variant and neighbors within 1.5 Mb whose significance falls off with distance
        lead_mb, lead_score = loci[number]
        offsets = np.concatenate([[0.0], rng.uniform(-locus_reach_mb, locus_reach_mb, n_neighbors)])
        score = (
            lead_score * np.exp(-np.abs(offsets) / 0.45) * np.concatenate([[1.0], rng.uniform(0.55, 1, n_neighbors)])
        )
        locus = pd.DataFrame(
            {CHROMOSOME: str(number), POSITION: ((lead_mb + offsets) * 1e6).astype(int), P_VALUE: 10.0**-score}
        )
        frame = pd.concat([frame, locus], ignore_index=True)
    frames.append(frame)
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
    "Odd chromosomes": ~significant & (rank % 2 == 0),
    "Even chromosomes": ~significant & (rank % 2 == 1),
    "Genome-wide hits": significant,
}

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=GRID,
    major_guide_stroke_color=GRID,
    guide_stroke_dasharray="none",
    major_guide_stroke_dasharray="none",
    colors=IMPRINT_PALETTE,
    title_font_size=66,
    label_font_size=40,
    major_label_font_size=40,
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
    show_x_guides=False,
    show_y_guides=True,
    range=(0, float(np.ceil(max(neg_log_p.max(), genome_wide))) + 1),
    xrange=(0, total_mb),
    explicit_size=True,
    margin=40,
    margin_bottom=130,
    spacing=40,
    css=[
        "file://style.css",
        "file://graph.css",
        "inline:.axis.x text { transform: translate(0, 26px); }",
        "inline:.axis.y text { transform: translate(-14px, 0); }",
        "inline:.axis .guides line { stroke-width: 1.5px; }",
    ],
)

# Chromosome numbers centered under their own stretch of the axis
chart.x_labels = [{"label": name, "value": float(offset_mb[name] + span_mb[name] / 2)} for name in span_mb.index]

for (name, mask), radius in zip(
    groups.items(), (BACKGROUND_DOT_RADIUS, BACKGROUND_DOT_RADIUS, HIT_DOT_RADIUS), strict=True
):
    points = [
        {"value": (float(x), float(y)), "label": f"Chr {c}: {pos / 1e6:.1f} Mb"}
        for x, y, c, pos in zip(x_mb[mask], neg_log_p[mask], df[CHROMOSOME][mask], df[POSITION][mask], strict=True)
    ]
    chart.add(
        name, points, stroke=False, show_dots=True, dots_size=radius, formatter=lambda p: f"−log₁₀ p = {p[1]:.2f}"
    )

# Threshold lines: two points each, stroked and dashed
dash = {"width": 6, "dasharray": "36, 20"}
chart.add(
    "Genome-wide (5×10⁻⁸)",
    [(0, genome_wide), (total_mb, genome_wide)],
    stroke=True,
    show_dots=False,
    stroke_style=dash,
    formatter=lambda p: f"−log₁₀ p = {p[1]:.2f}",
)
chart.add(
    "Suggestive (1×10⁻⁵)",
    [(0, suggestive), (total_mb, suggestive)],
    stroke=True,
    show_dots=False,
    stroke_style=dash,
    formatter=lambda p: f"−log₁₀ p = {p[1]:.2f}",
)

# Save
chart.render_to_file(f"plot-{THEME}.html")
chart.render_to_png(f"plot-{THEME}.png")
