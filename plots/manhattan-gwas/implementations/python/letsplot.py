"""anyplot.ai
manhattan-gwas: Manhattan Plot for GWAS
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-21
"""

import os

import numpy as np
import pandas as pd
from lets_plot import *


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
RULE = "rgba(26,26,23,0.10)" if THEME == "light" else "rgba(240,239,232,0.10)"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
GENOME_WIDE_P = 5e-8  # conventional genome-wide significance
SUGGESTIVE_P = 1e-5  # conventional suggestive threshold
N_VARIANTS = 44_000
LOCUS_SPAN = 1_500_000  # neighbors of a lead variant lie within 1.5 Mb of it
LOCUS_FLOOR = 0.3  # -log10 p where a column dips into the band

# Columns: set these to your table's column names
CHROMOSOME = "Chromosome"  # role: chromosome
POSITION = "Position (bp)"  # role: position
P_VALUE = "p-value"  # role: p_value

# Data: replace this block with your own table, for example df = pd.read_csv("gwas.csv")
rng = np.random.default_rng(42)
# GRCh38 chromosome lengths (bp), chromosomes 1-22
sizes = [
    248_956_422, 242_193_529, 198_295_559, 190_214_555, 181_538_259, 170_805_979, 159_345_973,
    145_138_636, 138_394_717, 133_797_422, 135_086_622, 133_275_309, 114_364_328, 107_043_718,
    101_991_189, 90_338_345, 83_257_441, 80_373_285, 58_617_616, 64_444_167, 46_709_983, 50_818_468,
]  # fmt: skip
# chromosome: (lead position as a share of its length, lead -log10 p, extra neighbors)
loci = {
    "1": (0.35, 6.4, 80),
    "2": (0.55, 11.1, 150),
    "5": (0.30, 5.8, 80),
    "6": (0.40, 11.7, 150),
    "8": (0.65, 6.9, 80),
    "11": (0.50, 10.4, 150),
    "14": (0.45, 6.1, 80),
    "17": (0.60, 11.9, 150),
    "19": (0.55, 6.6, 80),
}
n_locus_rows = sum(1 + n for _, _, n in loci.values())
n_background = N_VARIANTS - n_locus_rows
n_per_chrom = rng.multinomial(n_background, np.array(sizes) / sum(sizes))

frames = []
for i, (size, n) in enumerate(zip(sizes, n_per_chrom)):
    chrom = str(i + 1)
    positions = rng.integers(1, size, n)
    positions[-1] = size
    p_values = rng.uniform(0, 1, n)
    if chrom in loci:
        share, lead, n_near = loci[chrom]
        centre = int(share * size)
        # neighbors fall off with distance from the lead, from the lead's height into the band
        fall = (np.arange(1, n_near + 1) / n_near) ** 0.8
        near_logp = lead - (lead - LOCUS_FLOOR) * fall + rng.normal(0, 0.08, n_near)
        near_dist = fall ** (1 / 0.8) * LOCUS_SPAN * rng.uniform(0.92, 1.0, n_near)
        near_pos = np.clip(centre + rng.choice([-1, 1], n_near) * near_dist, 1, size).astype(int)
        positions = np.concatenate([positions, [centre], near_pos])
        p_values = np.concatenate([p_values, 10 ** -np.concatenate([[lead], np.minimum(near_logp, lead - 0.02)])])
    order = np.argsort(positions, kind="stable")
    frames.append(pd.DataFrame({CHROMOSOME: chrom, POSITION: positions[order], P_VALUE: p_values[order]}))
df = pd.concat(frames, ignore_index=True)

# Plot: reads only df and the constants above
NEG_LOG_P = f"-log₁₀({P_VALUE})"
df[NEG_LOG_P] = -np.log10(df[P_VALUE])

# Lay chromosomes end to end, in the order they appear in the data
chromosomes = list(dict.fromkeys(df[CHROMOSOME]))
extent = df.groupby(CHROMOSOME, sort=False)[POSITION].max()
offset = extent.cumsum() - extent
df["cumulative"] = df[POSITION] + df[CHROMOSOME].map(offset)
tick_positions = (offset + extent / 2).tolist()

# Alternate colors between adjacent chromosomes
chrom_rank = df[CHROMOSOME].map({c: i for i, c in enumerate(chromosomes)})
df["band"] = np.where(chrom_rank % 2 == 0, IMPRINT_PALETTE[0], IMPRINT_PALETTE[1])

genome_wide_threshold = -np.log10(GENOME_WIDE_P)
suggestive_threshold = -np.log10(SUGGESTIVE_P)

# Genome-wide hits are red and larger, drawn last so they sit on top of the band
hit = df[NEG_LOG_P] >= genome_wide_threshold
df["band"] = np.where(hit, IMPRINT_PALETTE[4], df["band"])
df["mark_size"] = np.where(hit, 1.8, 1.0)
df = df.sort_values(NEG_LOG_P, kind="stable")

# Narrow chromosomes crowd their names: alternate them onto a second row, upright
narrow = [c for c in chromosomes if extent[c] < 0.62 * extent.mean()]
second_row = set(narrow[::2]) if len(narrow) > 1 else set()
tick_labels = [f"\n{c}" if c in second_row else c for c in chromosomes]

# One hover box per variant: chromosome, position within it, p-value
hover = layer_tooltips().title(f"@{{{CHROMOSOME}}}").line(f"position|@{{{POSITION}}}").line(f"p-value|@{{{P_VALUE}}}")

plot = (
    ggplot(df, aes(x="cumulative", y=NEG_LOG_P, color="band", size="mark_size"))
    + geom_point(alpha=0.75, tooltips=hover)
    + scale_color_identity()
    + scale_size_identity()
    + geom_hline(yintercept=genome_wide_threshold, linetype="dashed", color=IMPRINT_PALETTE[4], size=0.6)
    + geom_hline(yintercept=suggestive_threshold, linetype="dotted", color=INK_MUTED, size=0.5)
    + labs(title="manhattan-gwas · python · letsplot · anyplot.ai", x=CHROMOSOME, y=NEG_LOG_P)
    + scale_x_continuous(breaks=tick_positions, labels=tick_labels, expand=[0.02, 0])
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_grid_major_y=element_line(color=RULE, size=0.3),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        plot_title=element_text(size=16, face="bold", color=INK),
        axis_title=element_text(size=12, color=INK),
        axis_text=element_text(size=10, color=INK_SOFT),
        axis_text_x=element_text(angle=0),
        axis_tooltip=element_blank(),
        axis_line=element_line(color=INK_SOFT, size=0.4),
    )
    + ggsize(800, 450)
)

ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
